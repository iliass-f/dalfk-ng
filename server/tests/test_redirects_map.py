"""Story 3.3 — single-hop 301 map, canonical validation and crawl evidence."""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest
from migration.import_legacy import run_import
from migration.redirects_map import (
    caddy_fragment,
    crawl_redirects,
    generate_map,
    load_legacy_urls,
    validate_map,
    write_artifacts,
)
from sqlalchemy.orm import Session

# The real legacy dump is a gitignored local artifact; skip (don't fail) when
# it is absent, e.g. in CI checkouts. Locally it still runs for real.
LEGACY_DUMP = Path(__file__).resolve().parents[2] / "legacy_backup" / "daralafak_2026_11_22_21_35_27.sql"
requires_legacy_dump = pytest.mark.skipif(
    not LEGACY_DUMP.exists(),
    reason="real legacy dump not present in this checkout (skipped on CI)",
)

CATEGORIES = """COPY public.categories_category (id, name) FROM stdin;
1\tالقانون المدني
\\.
"""

AUTHORS = """COPY public.authors_author (id, name, description) FROM stdin;
10\tعبد الله المرابط\tأستاذ القانون المدني.
\\.
"""

PUBLISHERS = """COPY public.publishers_publisher (id, name) FROM stdin;
4\tمكتبة دار الأفاق المغربية
\\.
"""

BOOKS = """COPY public.books_book (id, title, isbn, edition, description, price, y_dimension, x_dimension, pages, is_published, is_available, date_published, category_id, publisher_id) FROM stdin;
1\tالقانون المدني المغربي\t9789954120193\t2024\t<p>شرح.</p>\t100.00\t24\t17\t610\tt\tt\t2020\t1\t4
2\tTRAITE DE PROCÉDURE PÉNALE\t9789920391481\t2020\t<p>Texte.</p>\t150.50\t24\t17\t560\tt\tt\t2019\t1\t4
\\.
"""

BOOK_AUTHORS = """COPY public.books_book_authors (id, book_id, author_id) FROM stdin;
1\t1\t10
2\t2\t10
\\.
"""


def _write_dump(path: Path) -> Path:
    path.write_text(
        "\n".join([CATEGORIES, AUTHORS, PUBLISHERS, BOOKS, BOOK_AUTHORS]),
        encoding="utf-8",
    )
    return path


def test_default_map_is_single_hop_and_canonical(tmp_path: Path) -> None:
    dump = _write_dump(tmp_path / "dump.sql")
    report = generate_map(dump)

    assert report.total_urls == 2
    assert report.skipped == []
    assert report.redirects == {
        "/book/1": "/books/legacy-1",
        "/book/2": "/books/legacy-2-traite-de-procedure-penale",
    }
    assert set(report.redirects).isdisjoint(report.redirects.values())


def test_legacy_url_export_patterns_are_resolved(tmp_path: Path) -> None:
    dump = _write_dump(tmp_path / "dump.sql")
    urls_file = tmp_path / "legacy-urls.txt"
    urls_file.write_text(
        "\n".join(
            [
                "https://daralafak.example/books/1/?utm_source=search#top",
                "/books/2",
                "/books/traite-de-procedure-penale/",
                "/books/1/",
                "/books/legacy-1",
                "/books/999/",
            ]
        ),
        encoding="utf-8",
    )
    urls = load_legacy_urls(urls_file)
    report = generate_map(dump, urls=urls, urls_source=str(urls_file))

    assert report.redirects["/books/1/"] == "/books/legacy-1"
    assert report.redirects["/books/2"] == "/books/legacy-2-traite-de-procedure-penale"
    assert (
        report.redirects["/books/traite-de-procedure-penale/"]
        == "/books/legacy-2-traite-de-procedure-penale"
    )
    assert report.duplicates == 1  # the repeated /books/1/
    assert report.already_canonical == 1  # /books/legacy-1 is already final
    assert report.skipped[0].url == "/books/999/"
    assert "not in the dump" in report.skipped[0].reason
    assert set(report.redirects).isdisjoint(report.redirects.values())


def test_written_artifacts_are_single_hop_caddy_301s(tmp_path: Path) -> None:
    dump = _write_dump(tmp_path / "dump.sql")
    report = generate_map(dump)
    json_path = tmp_path / "legacy-301.json"
    caddy_path = tmp_path / "legacy-301.caddy"
    write_artifacts(report, json_path=json_path, caddy_path=caddy_path)

    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["count"] == 2
    assert payload["redirects"] == report.redirects

    fragment = caddy_path.read_text(encoding="utf-8")
    pattern = re.compile(r'^    "([^"]+)" "([^"]+)"$')
    parsed = [pattern.match(line) for line in fragment.splitlines()]
    parsed = [match for match in parsed if match]
    sources = {match.group(1) for match in parsed}
    targets = {match.group(2) for match in parsed}
    assert len(parsed) == len(report.redirects)
    assert sources == set(report.redirects)
    assert sources.isdisjoint(targets)
    assert targets == set(report.redirects.values())
    # One hash lookup, one conditional redir — never a route per path.
    assert "map {path} {dalfk_legacy_target} {" in fragment
    assert 'default ""' in fragment
    assert (
        'redir @has_dalfk_legacy_target {dalfk_legacy_target} 301'
        in fragment
    )


def test_unpublished_legacy_books_have_no_public_target(tmp_path: Path) -> None:
    dump = _write_dump(tmp_path / "dump.sql")
    text = dump.read_text(encoding="utf-8").replace(
        "560\tt\tt\t2019", "560\tf\tt\t2019"
    )
    dump.write_text(text, encoding="utf-8")

    generated = generate_map(dump)
    assert generated.redirects == {"/book/1": "/books/legacy-1"}

    explicit = generate_map(dump, urls=["/book/1/", "/book/2/"])
    assert explicit.redirects == {"/book/1/": "/books/legacy-1"}
    assert explicit.skipped[0].url == "/book/2/"
    assert "unpublished" in explicit.skipped[0].reason


def test_validation_confirms_canonical_pages_and_sitemap(
    tmp_path: Path, db_session: Session
) -> None:
    dump = _write_dump(tmp_path / "dump.sql")
    imported = run_import(dump, session=db_session, dry_run=False)
    db_session.commit()
    assert imported.skipped == []
    report = generate_map(dump)

    validation = validate_map(db_session, report.redirects)
    assert validation["ok"] is True, validation
    assert validation["redirectCount"] == 2
    assert validation["canonicalTargets"] == 2
    assert validation["bookCanonicalPages"] == 2
    assert validation["authorsExpected"] == validation["authorCanonicalPages"] == 1
    assert validation["redirectChains"] == []
    assert validation["targetsNotInSitemap"] == []
    assert validation["wrongCanonicalPath"] == []


def test_crawl_accepts_exact_301_and_reports_failures() -> None:
    redirects = {
        "/books/1/": "/books/legacy-1",
        "/books/2/": "/books/legacy-2-traite-de-procedure-penale",
    }

    def good_fetch(url: str, timeout: int):
        del timeout
        return 301, redirects[unquote(urlsplit(url).path)]

    good = crawl_redirects("https://shop.example", redirects, fetch=good_fetch)
    assert good == {
        "baseUrl": "https://shop.example",
        "checked": 2,
        "passed": 2,
        "failures": [],
        "ok": True,
    }

    def bad_fetch(url: str, timeout: int):
        del timeout
        path = unquote(urlsplit(url).path)
        if path == "/books/1/":
            return 302, redirects[path]
        if path == "/books/2/":
            return 301, "/books/1/"  # points at another legacy source: a chain
        return 404, None

    bad = crawl_redirects("https://shop.example", redirects, fetch=bad_fetch)
    assert bad["ok"] is False
    reasons = {item["url"]: item["reason"] for item in bad["failures"]}
    assert "expected 301" in reasons["/books/1/"]
    assert "redirect chain" in reasons["/books/2/"]


@requires_legacy_dump
def test_committed_deploy_artifacts_match_the_dump_and_wire_caddy() -> None:
    root = Path(__file__).resolve().parents[2]
    json_path = root / "deploy" / "redirects" / "legacy-301.json"
    caddy_path = root / "deploy" / "redirects" / "legacy-301.caddy"

    committed = json.loads(json_path.read_text(encoding="utf-8"))
    generated = generate_map(LEGACY_DUMP)
    assert committed["redirects"] == generated.redirects
    assert committed["count"] == generated.total_urls == 2088
    assert committed["skipped"] == []

    fragment = caddy_path.read_text(encoding="utf-8")
    # The map form: one pair per legacy path inside the single map block,
    # then exactly one conditional redir for the whole artifact.
    caddy_pairs = [
        line
        for line in fragment.splitlines()
        if line.startswith('    "')
    ]
    assert len(caddy_pairs) == committed["count"]
    assert all(pair.endswith('"') for pair in caddy_pairs)
    sources = {pair.split('"')[1] for pair in caddy_pairs}
    targets = {pair.split('"')[3] for pair in caddy_pairs}
    assert sources.isdisjoint(targets)
    redir_lines = [
        line for line in fragment.splitlines() if line.startswith("redir ")
    ]
    assert redir_lines == [
        'redir @has_dalfk_legacy_target {dalfk_legacy_target} 301'
    ]

    caddyfile = (root / "deploy" / "Caddyfile").read_text(encoding="utf-8")
    site_caddy = (root / "deploy" / "caddy" / "site.caddy").read_text(
        encoding="utf-8"
    )
    # Story 4.1 moved the shared site directives, including the 301 import,
    # into the snippet both the dev and production Caddyfiles import.
    assert "import /etc/caddy/site.caddy" in caddyfile
    assert "import /etc/caddy/redirects/legacy-301.caddy" in site_caddy
    compose = (root / "deploy" / "compose.dev.yaml").read_text(encoding="utf-8")
    assert "./redirects:/etc/caddy/redirects:ro" in compose
    assert (
        caddy_fragment(generated.redirects).count("\n    \"") == min(
            generated.total_urls, len(generated.redirects)
        )
    )
    # The map form: one hash lookup per request, never a route per path.
    fragment = caddy_fragment(generated.redirects)
    assert "map {path} {dalfk_legacy_target} {" in fragment
    assert 'default ""' in fragment
    assert fragment.count("\nredir ") == 1
