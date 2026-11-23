"""Legacy author portraits and bios (Story 1.14).

The Story-3.1 catalog import mapped authors by name only. The legacy site also
carried portraits (``authors_author.photo``) and bios
(``authors_author.description``); this importer completes that inheritance:

* bios are nh3-sanitized with the description allow-list before storage;
* every referenced portrait is verified to exist before ingest, and a missing
  or unsafe file is reported — never silently dropped;
* each present portrait flows through the **one** media pipeline as the
  distinct ``author_photo`` kind. Validation, metadata stripping, resize and
  the hash-versioned store are shared; only the seal watermark is skipped by
  kind (a portrait is not a published scan — DR-1 still holds).

Dry-run is the default. ``--apply`` requires the Story-3.1 catalog import to
have run first, though it can also create any author the catalog import did not.
The report reconciles photos and non-empty bios 1:1 and records the 100 %
audit result.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.config import Settings
from app.models.catalog import Author
from app.models.enums import IngestStatus
from app.services import catalog
from app.services import description as description_service
from app.services.media import audit as media_audit
from app.services.media import jobs as media_jobs
from app.services.media.errors import MediaError
from sqlalchemy import select
from sqlalchemy.orm import Session

from migration.import_legacy import _author_slug, _optional, _text, parse_dump


@dataclass(frozen=True)
class SkippedAuthorAsset:
    legacy_id: int
    kind: str
    path: str
    reason: str


@dataclass(frozen=True)
class AuthorCandidate:
    legacy_id: int
    slug: str
    name: str
    bio_html: str | None
    photo_ref: str | None
    photo_path: Path | None
    photo_reason: str | None = None


@dataclass
class AuthorImportReport:
    dump: str
    legacy_media: str
    dry_run: bool
    limited_to: int | None = None
    source_counts: dict[str, int] = field(default_factory=dict)
    planned: dict[str, int] = field(default_factory=dict)
    migrated: dict[str, int] = field(default_factory=dict)
    already_present: dict[str, int] = field(default_factory=dict)
    created: int = 0
    bios_updated: int = 0
    skipped: list[SkippedAuthorAsset] = field(default_factory=list)
    reconciliation: dict[str, dict[str, Any]] = field(default_factory=dict)
    audit: dict[str, Any] | None = None

    @property
    def skipped_count(self) -> int:
        return len(self.skipped)

    def to_dict(self) -> dict[str, Any]:
        return {
            "dump": self.dump,
            "legacyMedia": self.legacy_media,
            "dryRun": self.dry_run,
            "limitedTo": self.limited_to,
            "sourceCounts": self.source_counts,
            "planned": self.planned,
            "migrated": self.migrated,
            "alreadyPresent": self.already_present,
            "created": self.created,
            "biosUpdated": self.bios_updated,
            "skipped": [
                {
                    "legacyId": item.legacy_id,
                    "kind": item.kind,
                    "path": item.path,
                    "reason": item.reason,
                }
                for item in self.skipped
            ],
            "skippedCount": len(self.skipped),
            "reconciliation": self.reconciliation,
            "audit": self.audit,
        }


def _safe_photo_path(
    root: Path, relative: str
) -> tuple[Path | None, str | None]:
    cleaned = relative.replace("\\", "/").strip().lstrip("/")
    if not cleaned:
        return None, "empty photo path"
    candidate = (root / cleaned).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None, "path escapes the legacy media root"
    if not candidate.is_file():
        return None, "source photo file is missing"
    return candidate, None


def _candidates(
    dump: Path | str, legacy_media: Path | str
) -> tuple[list[AuthorCandidate], dict[str, int]]:
    root = Path(legacy_media).resolve()
    rows = sorted(
        parse_dump(dump).get("authors_author", []),
        key=lambda item: int(item.get("id") or 0),
    )
    candidates: list[AuthorCandidate] = []
    counts = {
        "authors": 0,
        "photos": 0,
        "photoFilesPresent": 0,
        "photoFilesMissing": 0,
        "bios": 0,
        "emptyBios": 0,
    }

    for row in rows:
        legacy_id = int(row.get("id") or 0)
        name = _text(row, "name")
        if legacy_id <= 0 or not name:
            continue
        counts["authors"] += 1
        bio_raw = _optional(row, "description")
        bio_html = description_service.sanitize_description(bio_raw)
        if bio_raw:
            counts["bios"] += 1
        else:
            counts["emptyBios"] += 1

        photo_ref = _optional(row, "photo")
        photo_path: Path | None = None
        photo_reason: str | None = None
        if photo_ref:
            counts["photos"] += 1
            photo_path, photo_reason = _safe_photo_path(root, photo_ref)
            if photo_path is not None:
                counts["photoFilesPresent"] += 1
            else:
                counts["photoFilesMissing"] += 1
                if photo_reason is None:  # pragma: no cover - defensive
                    photo_reason = "unreadable photo path"

        candidates.append(
            AuthorCandidate(
                legacy_id=legacy_id,
                slug=_author_slug(legacy_id, name),
                name=name,
                bio_html=bio_html,
                photo_ref=photo_ref,
                photo_path=photo_path,
                photo_reason=photo_reason,
            )
        )
    return candidates, counts


def _reconcile(
    report: AuthorImportReport,
    candidates: list[AuthorCandidate],
    counts: dict[str, int],
    *,
    session: Session | None,
) -> dict[str, dict[str, Any]]:
    skipped_photos = sum(1 for item in report.skipped if item.kind == "photo")
    if session is None:
        planned_photos = report.planned.get("photos", 0)
        return {
            "photos": {
                "source": counts["photos"],
                "migrated": planned_photos,
                "alreadyPresent": 0,
                "skipped": skipped_photos,
                "ok": counts["photos"] == planned_photos + skipped_photos,
            },
            "bios": {
                "source": counts["bios"],
                "stored": None,
                "ok": True,
                "note": "dry run — nothing written",
            },
            "emptyBios": {
                "source": counts["emptyBios"],
                "storedEmpty": None,
                "ok": True,
                "note": "dry run — nothing written",
            },
        }

    slugs = [candidate.slug for candidate in candidates]
    rows = session.execute(
        select(Author.slug, Author.bio).where(Author.slug.in_(slugs))
    ).all()
    bio_slugs = {
        candidate.slug for candidate in candidates if candidate.bio_html is not None
    }
    empty_slugs = {
        candidate.slug for candidate in candidates if candidate.bio_html is None
    }
    stored_bios = sum(
        1 for slug, bio in rows if slug in bio_slugs and bio and bio.strip()
    )
    stored_empty = sum(
        1
        for slug, bio in rows
        if slug in empty_slugs and not (bio and bio.strip())
    )
    photos = {
        "source": counts["photos"],
        "migrated": report.migrated.get("photos", 0),
        "alreadyPresent": report.already_present.get("photos", 0),
        "skipped": skipped_photos,
        "ok": counts["photos"]
        == report.migrated.get("photos", 0)
        + report.already_present.get("photos", 0)
        + skipped_photos,
    }
    return {
        "photos": photos,
        "bios": {
            "source": counts["bios"],
            "stored": stored_bios,
            "ok": stored_bios == counts["bios"],
        },
        "emptyBios": {
            "source": counts["emptyBios"],
            "storedEmpty": stored_empty,
            "ok": stored_empty == counts["emptyBios"],
        },
    }


def run_author_import(
    dump: Path | str,
    legacy_media: Path | str,
    *,
    session: Session | None = None,
    settings: Settings | None = None,
    dry_run: bool = True,
    limit: int | None = None,
    run_audit: bool = True,
) -> AuthorImportReport:
    """Account for every legacy author, then (on apply) map bios and photos."""
    if not dry_run and (session is None or settings is None):
        raise ValueError("an apply run requires a database session and settings")

    candidates, counts = _candidates(dump, legacy_media)
    report = AuthorImportReport(
        dump=str(dump),
        legacy_media=str(legacy_media),
        dry_run=dry_run,
        limited_to=limit,
        source_counts=counts,
        migrated={"photos": 0},
        already_present={"photos": 0},
    )

    available_photos = sum(
        1 for candidate in candidates if candidate.photo_ref and candidate.photo_reason is None
    )
    report.planned = {
        "photos": min(limit, available_photos) if limit is not None else available_photos,
        "bios": sum(1 for candidate in candidates if candidate.bio_html),
    }
    report.skipped = [
        SkippedAuthorAsset(
            candidate.legacy_id,
            "photo",
            candidate.photo_ref or "",
            candidate.photo_reason or "unreadable photo path",
        )
        for candidate in candidates
        if candidate.photo_reason is not None
    ]

    if dry_run:
        report.reconciliation = _reconcile(
            report, candidates, counts, session=None
        )
        return report

    assert session is not None and settings is not None
    photo_attempts = 0
    for candidate in candidates:
        author = session.scalar(
            select(Author).where(Author.slug == candidate.slug)
        )
        if author is None:
            author = catalog.create_author(
                session,
                slug=candidate.slug,
                name_ar=candidate.name,
                bio=candidate.bio_html,
            )
            report.created += 1
        elif author.bio != candidate.bio_html:
            catalog.update_author_profile(
                session, author, bio=candidate.bio_html
            )
            report.bios_updated += 1

        if candidate.photo_ref is None or candidate.photo_reason is not None:
            continue
        if limit is not None and photo_attempts >= limit:
            # A rehearsal leaves a deliberate, reported gap (reconciliation
            # stays red until the full run).
            continue
        photo_attempts += 1
        if author.photo_path:
            report.already_present["photos"] = (
                report.already_present.get("photos", 0) + 1
            )
            continue
        try:
            assert candidate.photo_path is not None
            data = candidate.photo_path.read_bytes()
            job = media_jobs.ingest_author_photo(
                session,
                author=author,
                filename=candidate.photo_path.name,
                data=data,
                settings=settings,
            )
        except MediaError as exc:
            report.skipped.append(
                SkippedAuthorAsset(
                    candidate.legacy_id,
                    "photo",
                    candidate.photo_ref or "",
                    f"{exc.code}: {exc.cause_ar} {exc.next_step_ar}",
                )
            )
            continue
        except OSError as exc:
            report.skipped.append(
                SkippedAuthorAsset(
                    candidate.legacy_id,
                    "photo",
                    candidate.photo_ref or "",
                    f"could not read the legacy file: {exc}",
                )
            )
            continue

        if job.status is not IngestStatus.DONE or not author.photo_path:
            report.skipped.append(
                SkippedAuthorAsset(
                    candidate.legacy_id,
                    "photo",
                    candidate.photo_ref or "",
                    job.error_message_ar or "the ingest pipeline rejected the portrait",
                )
            )
            continue
        report.migrated["photos"] = report.migrated.get("photos", 0) + 1

    session.flush()
    report.reconciliation = _reconcile(
        report, candidates, counts, session=session
    )

    if run_audit:
        audit_report = media_audit.run_audit(
            session,
            media_root=settings.media_root,
            sample_percent=100,
            commit=False,
        )
        report.audit = {
            "publishedAssets": audit_report.published_assets,
            "checked": audit_report.checked,
            "passed": audit_report.passed,
            "missing": audit_report.missing_count,
        }
        session.flush()
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Import legacy author portraits and sanitized bios."
    )
    parser.add_argument("--dump", required=True, type=Path)
    parser.add_argument(
        "--legacy-media",
        required=True,
        type=Path,
        help="root directory containing the legacy photos/ tree",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="write bios/portraits (default: dry run)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="ingest at most N portraits (rehearsal); bios still update",
    )
    parser.add_argument("--report", type=Path)
    parser.add_argument(
        "--no-audit",
        action="store_true",
        help="skip the post-apply 100%% audit",
    )
    args = parser.parse_args(argv)

    if args.apply:
        from app.config import get_settings
        from app.db import session_scope

        settings = get_settings()
        with session_scope() as session:
            report = run_author_import(
                args.dump,
                args.legacy_media,
                session=session,
                settings=settings,
                dry_run=False,
                limit=args.limit,
                run_audit=not args.no_audit,
            )
    else:
        report = run_author_import(
            args.dump,
            args.legacy_media,
            dry_run=True,
            limit=args.limit,
        )

    payload = json.dumps(report.to_dict(), ensure_ascii=False, indent=2)
    if args.report:
        args.report.write_text(payload + "\n", encoding="utf-8")
    else:
        sys.stdout.write(payload + "\n")

    reconciled = all(item["ok"] for item in report.reconciliation.values())
    audit_ok = report.audit is None or int(report.audit.get("missing", 0)) == 0
    return 0 if reconciled and audit_ok else 1


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
