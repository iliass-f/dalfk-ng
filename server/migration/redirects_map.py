"""Legacy 301 map generation and validation (Story 3.3 / FR-16).

Every legacy book URL maps to exactly one final canonical ``/books/{slug}``.
The target is computed from the Story 3.1 deterministic slug, never from the
legacy path itself, so a redirect can never chain: the map is single-hop by
construction, and validation refuses any map where a target is also a source.

Two engines consume the same artifact:

* production: a generated Caddy fragment of exact-path ``redir … 301`` lines,
  imported by ``deploy/Caddyfile`` and mounted into the Caddy container;
* validation/cutover: this module's static checks and HTTP crawl, run against
  the deployed site, asserting 301 + expected Location with no chains.

The legacy URL list is an input artifact (Search Console export / old sitemap).
When it is omitted, the generator covers the legacy Django id convention
``/book/<id>`` (singular, no trailing slash — verified against the live site
2026-11-23: ``/book/2128`` → 200, ``/books/2128/`` → 404, ``/book/2128/`` →
404) for every published book in the dump; the cutover supplies the real
export with ``--urls``.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.services import listing
from sqlalchemy.orm import Session

from migration.import_legacy import _ascii_slug, edition_slug, parse_dump

_ID_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"^/(?:books?|livres?)/(\d+)(?:/|$)"),
    re.compile(r"^/كتاب/(\d+)(?:/|$)"),
    re.compile(r"/(\d+)/?$"),
)
_LEGACY_SLUG_ID = re.compile(r"^legacy-(\d+)(?:-|$)")


@dataclass(frozen=True)
class SkippedUrl:
    url: str
    reason: str


@dataclass
class RedirectMap:
    redirects: dict[str, str] = field(default_factory=dict)
    skipped: list[SkippedUrl] = field(default_factory=list)
    duplicates: int = 0
    already_canonical: int = 0
    total_urls: int = 0
    urls_source: str = "generated-default"

    def to_dict(self) -> dict[str, Any]:
        return {
            "generatedAt": datetime.now(UTC).isoformat(),
            "urlsSource": self.urls_source,
            "totalUrls": self.total_urls,
            "count": len(self.redirects),
            "duplicates": self.duplicates,
            "alreadyCanonical": self.already_canonical,
            "skipped": [
                {"url": item.url, "reason": item.reason} for item in self.skipped
            ],
            "redirects": dict(sorted(self.redirects.items())),
        }


def _normalize_url(raw: str) -> str | None:
    text = raw.strip()
    if not text or text.startswith("#"):
        return None
    parsed = urllib.parse.urlsplit(text)
    path = (
        parsed.path
        if parsed.scheme or parsed.netloc
        else text.split("?", 1)[0].split("#", 1)[0]
    )
    path = urllib.parse.unquote(path)
    if not path.startswith("/"):
        path = "/" + path
    return path


def _unicode_slug(text: str) -> str:
    lowered = text.strip().lower()
    normalized = re.sub(r"[^\w\u0600-\u06FF]+", "-", lowered)
    return normalized.strip("-")


def load_legacy_urls(path: Path | str) -> list[str]:
    """One path or absolute URL per line; blank lines and ``#`` ignored."""
    urls: list[str] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        normalized = _normalize_url(line)
        if normalized is not None:
            urls.append(normalized)
    return urls


def default_legacy_urls(dump: Path | str) -> list[str]:
    """The legacy id URLs for published books; drafts had no public URL."""
    tables = parse_dump(dump)
    urls: list[str] = []
    for row in tables.get("books_book", []):
        raw = row.get("id")
        if not raw:
            continue
        if (row.get("is_published") or "").strip() not in {"t", "true", "1"}:
            continue
        try:
            legacy_id = int(raw)
        except ValueError:
            continue
        urls.append(f"/book/{legacy_id}")
    return urls


def _book_indexes(
    dump: Path | str,
) -> tuple[dict[int, str], dict[str, set[int]], set[int]]:
    tables = parse_dump(dump)
    books: dict[int, str] = {}
    by_slug: dict[str, set[int]] = {}
    published: set[int] = set()
    for row in tables.get("books_book", []):
        try:
            legacy_id = int(row.get("id") or 0)
        except ValueError:
            continue
        if legacy_id <= 0:
            continue
        title = (row.get("title") or "").strip()
        if not title:
            continue
        books[legacy_id] = title
        if (row.get("is_published") or "").strip() in {"t", "true", "1"}:
            published.add(legacy_id)
        for candidate in {_ascii_slug(title), _unicode_slug(title)}:
            if candidate:
                by_slug.setdefault(candidate, set()).add(legacy_id)
    return books, by_slug, published


def _resolve_legacy_id(
    path: str, books: dict[int, str], by_slug: dict[str, set[int]]
) -> tuple[int | None, str | None]:
    for pattern in _ID_PATTERNS:
        match = pattern.search(path)
        if match:
            candidate = int(match.group(1))
            if candidate in books:
                return candidate, None
            return None, f"legacy book id {candidate} is not in the dump"

    segment = path.rstrip("/").rsplit("/", 1)[-1]
    match = _LEGACY_SLUG_ID.match(segment)
    if match:
        candidate = int(match.group(1))
        if candidate in books:
            return candidate, None
        return None, f"legacy book id {candidate} is not in the dump"

    matches = by_slug.get(segment, set())
    if len(matches) == 1:
        return next(iter(matches)), None
    if len(matches) > 1:
        return None, "title slug matches more than one legacy book"
    return None, "no legacy book matches this URL"


def generate_map(
    dump: Path | str,
    *,
    urls: list[str] | None = None,
    urls_source: str = "generated-default",
) -> RedirectMap:
    books, by_slug, published = _book_indexes(dump)
    paths = urls if urls is not None else default_legacy_urls(dump)
    report = RedirectMap(urls_source=urls_source, total_urls=len(paths))
    seen: set[str] = set()

    for path in paths:
        normalized = _normalize_url(path)
        if normalized is None:
            continue
        if normalized in seen:
            report.duplicates += 1
            continue
        seen.add(normalized)

        legacy_id, reason = _resolve_legacy_id(normalized, books, by_slug)
        if legacy_id is None:
            report.skipped.append(SkippedUrl(normalized, reason or "unmapped"))
            continue
        if legacy_id not in published:
            report.skipped.append(
                SkippedUrl(
                    normalized,
                    "legacy book is unpublished; no public target exists",
                )
            )
            continue
        target = f"/books/{edition_slug(legacy_id, books[legacy_id])}"
        if normalized == target:
            report.already_canonical += 1
            continue
        report.redirects[normalized] = target

    return report


def _caddy_token(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def caddy_fragment(redirects: dict[str, str]) -> str:
    """Render the map as a Caddy ``map`` + one conditional ``redir``.

    A ``redir`` directive per legacy path compiles to one route per entry,
    and Caddy evaluates routes linearly: 2,090 routes cost ~6 ms of edge
    CPU per request on the 1 GB droplet, capping static serving at
    ~150 rps (Little's law: 100 concurrent ÷ 150 rps ≈ 667 ms — the
    measured NFR-4 p50). One ``map`` is a hash lookup per request, so the
    same artifact is a constant-cost check instead of a 2,090-step walk.
    The explicit ``default ""`` guarantees an unmatched path can never
    carry a stale placeholder into a redirect.
    """
    lines = [
        "# Generated by migration/redirects_map.py (Story 3.3 / FR-16).",
        "# Do not edit by hand: regenerate from the dump + legacy URL export.",
        f"# {len(redirects)} legacy paths as one map lookup (single-hop 301).",
        "",
        "map {path} {dalfk_legacy_target} {",
    ]
    for source, target in sorted(redirects.items()):
        lines.append(f"    {_caddy_token(source)} {_caddy_token(target)}")
    lines += [
        '    default ""',
        "}",
        "",
        '@has_dalfk_legacy_target expression "{dalfk_legacy_target} != \\"\\""',
        "redir @has_dalfk_legacy_target {dalfk_legacy_target} 301",
    ]
    return "\n".join(lines) + "\n"


def write_artifacts(
    report: RedirectMap,
    *,
    json_path: Path | str,
    caddy_path: Path | str,
) -> None:
    json_file = Path(json_path)
    caddy_file = Path(caddy_path)
    json_file.parent.mkdir(parents=True, exist_ok=True)
    caddy_file.parent.mkdir(parents=True, exist_ok=True)
    json_file.write_text(
        json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    caddy_file.write_text(caddy_fragment(report.redirects), encoding="utf-8")


def validate_map(session: Session, redirects: dict[str, str]) -> dict[str, Any]:
    """Confirm every target is exactly one canonical book page in the sitemap."""
    sitemap = set(listing.sitemap_paths(session)["paths"])
    author_index = listing.author_index(session)
    expected_authors = {f"/authors/{author['slug']}" for author in author_index}
    sitemap_authors = {
        path
        for path in sitemap
        if path.startswith("/authors/") and path.count("/") == 2
    }

    missing_pages: list[str] = []
    not_in_sitemap: list[str] = []
    wrong_canonical: list[str] = []

    for target in sorted(set(redirects.values())):
        slug = target.removeprefix("/books/")
        detail = listing.book_detail(session, slug)
        if detail is None:
            missing_pages.append(target)
            continue
        if detail["canonicalPath"] != target:
            wrong_canonical.append(target)
        if target not in sitemap:
            not_in_sitemap.append(target)

    keys = set(redirects)
    targets = set(redirects.values())
    chains = sorted(keys & targets)
    duplicate_targets = len(redirects) - len(set(redirects.values()))

    return {
        "redirectCount": len(redirects),
        "canonicalTargets": len(targets),
        "duplicateTargets": duplicate_targets,
        "missingTargetPages": missing_pages,
        "targetsNotInSitemap": not_in_sitemap,
        "wrongCanonicalPath": wrong_canonical,
        "redirectChains": chains,
        "bookCanonicalPages": len(targets) - len(missing_pages),
        "authorCanonicalPages": len(expected_authors & sitemap_authors),
        "authorsExpected": len(expected_authors),
        # Many legacy URLs may legitimately collapse onto one canonical page;
        # duplicate targets are reported but are not a failure.
        "ok": not (
            missing_pages or not_in_sitemap or wrong_canonical or chains
        )
        and expected_authors == sitemap_authors,
    }


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
        return None


def _default_fetch(url: str, timeout: int) -> tuple[int, str | None]:
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(url, method="GET")
    try:
        with opener.open(request, timeout=timeout) as response:
            return int(response.status), response.headers.get("Location")
    except urllib.error.HTTPError as exc:
        return int(exc.code), exc.headers.get("Location") if exc.headers else None


Fetch = Callable[[str, int], "tuple[int, str | None]"]


def crawl_redirects(
    base_url: str,
    redirects: dict[str, str],
    *,
    fetch: Fetch = _default_fetch,
    timeout: int = 15,
) -> dict[str, Any]:
    """Request every legacy URL once; 301 + exact final Location or it fails."""
    failures: list[dict[str, Any]] = []
    base = base_url.rstrip("/")
    for source, target in sorted(redirects.items()):
        url = base + urllib.parse.quote(source, safe="/")
        status, location = fetch(url, timeout)
        reason: str | None = None
        if status != 301:
            reason = f"status {status}, expected 301"
        elif not location:
            reason = "301 without a Location header"
        else:
            parsed = urllib.parse.urlsplit(location)
            final_path = parsed.path or location
            if urllib.parse.unquote(final_path) in redirects:
                reason = "redirect chain: target is also a legacy source"
            elif final_path != target:
                reason = f"Location {final_path!r}, expected {target!r}"
        if reason:
            failures.append(
                {
                    "url": source,
                    "status": status,
                    "location": location,
                    "reason": reason,
                }
            )
    return {
        "baseUrl": base,
        "checked": len(redirects),
        "passed": len(redirects) - len(failures),
        "failures": failures,
        "ok": not failures,
    }


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(
        description="Generate and validate the legacy 301 map (dry-safe)."
    )
    parser.add_argument("--dump", required=True, type=Path)
    parser.add_argument(
        "--urls",
        type=Path,
        help="legacy URL export (one path/URL per line); default /book/<id>",
    )
    parser.add_argument(
        "--out-json",
        type=Path,
        default=root / "deploy" / "redirects" / "legacy-301.json",
    )
    parser.add_argument(
        "--out-caddy",
        type=Path,
        default=root / "deploy" / "redirects" / "legacy-301.caddy",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--report", type=Path)
    parser.add_argument(
        "--validate",
        action="store_true",
        help="check targets against the current database/sitemap",
    )
    parser.add_argument("--crawl-base-url", help="crawl a live site for the 301s")
    args = parser.parse_args(argv)

    urls = load_legacy_urls(args.urls) if args.urls else None
    report = generate_map(
        args.dump,
        urls=urls,
        urls_source=str(args.urls) if args.urls else "generated-default",
    )

    payload: dict[str, Any] = {
        "map": {
            "totalUrls": report.total_urls,
            "count": len(report.redirects),
            "duplicates": report.duplicates,
            "alreadyCanonical": report.already_canonical,
            "skipped": [
                {"url": item.url, "reason": item.reason} for item in report.skipped
            ],
        },
        "validation": None,
        "crawl": None,
    }

    if not args.dry_run:
        write_artifacts(
            report,
            json_path=args.out_json,
            caddy_path=args.out_caddy,
        )

    if args.validate:
        from app.db import session_scope

        with session_scope() as session:
            payload["validation"] = validate_map(session, report.redirects)

    if args.crawl_base_url:
        payload["crawl"] = crawl_redirects(
            args.crawl_base_url, report.redirects
        )

    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.report:
        args.report.write_text(text + "\n", encoding="utf-8")
    else:
        sys.stdout.write(text + "\n")

    ok = not report.skipped
    if payload["validation"] is not None:
        ok = ok and bool(payload["validation"]["ok"])
    if payload["crawl"] is not None:
        ok = ok and bool(payload["crawl"]["ok"])
    return 0 if ok else 1


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
