"""Story 3.4 — cutover rehearsal: import, 301 activation, crawl, evidence."""

from __future__ import annotations

import json
import os
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from app.db import create_db_engine
from app.models.catalog import Edition
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

from media_helpers import cover_image_bytes, summary_pdf_bytes

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "deploy" / "scripts" / "cutover.sh"

DUMP = """COPY public.categories_category (id, name) FROM stdin;
1\tالقانون المدني
\\.
COPY public.authors_author (id, name, description) FROM stdin;
10\tعبد الله المرابط\tأستاذ القانون المدني.
\\.
COPY public.publishers_publisher (id, name) FROM stdin;
4\tمكتبة دار الأفاق المغربية
\\.
COPY public.books_book (id, title, isbn, edition, description, price, y_dimension, x_dimension, pages, is_published, is_available, date_published, category_id, publisher_id, front_image, back_image, summary) FROM stdin;
1\tالقانون المدني المغربي\t9789954120193\t2024\t<p>شرح.</p>\t100.00\t24\t17\t610\tt\tt\t2020\t1\t4\tphotos/f1.png\tphotos/b1.png\tsummaries/s1.pdf
2\tTRAITE DE PROCÉDURE PÉNALE\t9789920391481\t2020\t<p>Texte.</p>\t150.50\t24\t17\t560\tt\tt\t2019\t1\t4\tphotos/f2.png\t\\N\t\\N
\\.
COPY public.books_book_authors (id, book_id, author_id) FROM stdin;
1\t1\t10
2\t2\t10
\\.
"""


def _write_fixtures(tmp_path: Path) -> tuple[Path, Path, Path]:
    dump = tmp_path / "dump.sql"
    dump.write_text(DUMP, encoding="utf-8")

    media = tmp_path / "legacy-media"
    (media / "photos").mkdir(parents=True)
    (media / "summaries").mkdir(parents=True)
    (media / "photos" / "f1.png").write_bytes(cover_image_bytes())
    (media / "photos" / "b1.png").write_bytes(cover_image_bytes())
    (media / "photos" / "f2.png").write_bytes(cover_image_bytes())
    (media / "summaries" / "s1.pdf").write_bytes(summary_pdf_bytes(pages=2))

    urls = tmp_path / "legacy-urls.txt"
    urls.write_text("/books/1/\n/books/2/\n", encoding="utf-8")
    return dump, media, urls


def _env(tmp_path: Path, *, base_url: str | None = None) -> dict[str, str]:
    redirects_json = tmp_path / "legacy-301.json"
    redirects_caddy = tmp_path / "legacy-301.caddy"
    env = {
        **os.environ,
        "CUTOVER_MODE": "host",
        "DALFK_ENVIRONMENT": "test",
        "DALFK_DATABASE_URL": f"sqlite:///{tmp_path / 'cutover.db'}",
        "DALFK_SECRET_KEY": "cutover-rehearsal-secret-key",
        "DALFK_MEDIA_ROOT": str(tmp_path / "media"),
        "DALFK_INGEST_STAGING_ROOT": str(tmp_path / "staging"),
        "DALFK_WEB_STATIC_ROOT": str(tmp_path / "web"),
        "DALFK_ADMIN_ROOT": str(tmp_path / "admin"),
        "DALFK_ADMIN_FREEZE_FILE": str(tmp_path / "admin-frozen"),
        "CUTOVER_STATE_DIR": str(tmp_path / "state"),
        "CUTOVER_EVIDENCE_DIR": str(tmp_path / "evidence"),
        "CUTOVER_ALLOW_MANUAL_BASELINE": "1",
        "CUTOVER_DNS_CONFIRMED": "1",
        "CUTOVER_REDIRECTS_JSON": str(redirects_json),
        "CUTOVER_REDIRECTS_CADDY": str(redirects_caddy),
    }
    if base_url:
        env["CUTOVER_BASE_URL"] = base_url
    return env


def _run(
    args: list[str], env: dict[str, str], *, expected: int = 0
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["bash", str(SCRIPT), *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == expected, (
        f"{args} exited {result.returncode}\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )
    return result


class RedirectHandler(BaseHTTPRequestHandler):
    json_path = ""

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler contract
        path = urlsplit(self.path).path
        try:
            payload = json.loads(Path(self.json_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            payload = {}
        target = payload.get("redirects", {}).get(path)
        if target:
            self.send_response(301)
            self.send_header("Location", target)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args) -> None:  # silence the rehearsal server
        del args


@pytest.fixture
def redirect_server(tmp_path: Path):
    RedirectHandler.json_path = str(tmp_path / "legacy-301.json")
    server = ThreadingHTTPServer(("127.0.0.1", 0), RedirectHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        thread.join(timeout=5)


def test_rehearsal_runs_import_301_and_crawl_with_evidence(
    tmp_path: Path, redirect_server: str
) -> None:
    dump, media, urls = _write_fixtures(tmp_path)
    env = _env(tmp_path, base_url=redirect_server)
    env.update(
        {
            "DALFK_DUMP": str(dump),
            "DALFK_LEGACY_MEDIA": str(media),
            "DALFK_LEGACY_URLS": str(urls),
        }
    )
    freeze_file = Path(env["DALFK_ADMIN_FREEZE_FILE"])

    result = _run(["run"], env)
    assert "FAILED" not in result.stdout

    status = _run(["status"], env).stdout
    for step in (
        "baseline",
        "freeze",
        "migrate",
        "import",
        "media",
        "redirects",
        "dns",
        "crawl",
        "unfreeze",
    ):
        assert f"{step}" in status
        assert "ok" in status.split(step, 1)[1].splitlines()[0]
    assert not freeze_file.exists()

    evidence = tmp_path / "evidence"
    summary = json.loads((evidence / "summary.json").read_text(encoding="utf-8"))
    assert summary["result"] == "passed"
    assert all(
        item["status"] == "ok" for item in summary["steps"].values()
    ), summary["steps"]
    for attachment in ("import.json", "media.json", "redirects.json", "crawl.json"):
        assert (evidence / attachment).is_file()

    import_report = json.loads((evidence / "import.json").read_text(encoding="utf-8"))
    assert all(
        item["ok"] for item in import_report["reconciliation"].values()
    )
    crawl = json.loads((evidence / "crawl.json").read_text(encoding="utf-8"))
    assert crawl["crawl"]["checked"] == 2
    assert crawl["crawl"]["ok"] is True

    engine = create_db_engine(env["DALFK_DATABASE_URL"])
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    session = factory()
    try:
        assert int(session.scalar(select(func.count(Edition.id))) or 0) == 2
        first = session.scalar(select(Edition).where(Edition.slug == "legacy-1"))
        assert first is not None
        assert first.cover_front_path and first.cover_back_path and first.summary_path
        second = session.scalar(
            select(Edition).where(
                Edition.slug == "legacy-2-traite-de-procedure-penale"
            )
        )
        assert second is not None
        assert second.cover_front_path is not None
        assert second.summary_path is None
    finally:
        session.close()
        engine.dispose()

    # Individual steps are re-runnable; the deterministic import is idempotent.
    again = _run(["step", "import"], env)
    report = json.loads((tmp_path / "state" / "work" / "import.json").read_text("utf-8"))
    assert report["alreadyPresent"] == 2
    assert "reconciled" in again.stdout


def test_failure_halts_marks_state_and_releases_freeze(tmp_path: Path) -> None:
    dump, media, urls = _write_fixtures(tmp_path)
    env = _env(tmp_path)  # deliberately no CUTOVER_BASE_URL
    env.update(
        {
            "DALFK_DUMP": str(dump),
            "DALFK_LEGACY_MEDIA": str(media),
            "DALFK_LEGACY_URLS": str(urls),
        }
    )
    freeze_file = Path(env["DALFK_ADMIN_FREEZE_FILE"])

    for step in ("baseline", "freeze", "migrate", "import", "media", "redirects", "dns"):
        _run(["step", step], env)
    assert freeze_file.is_file()

    failed = _run(["step", "crawl"], env, expected=2)
    assert "FAILED at step 'crawl'" in failed.stdout
    assert not freeze_file.exists()
    assert json.loads((tmp_path / "state" / "crawl.state").read_text("utf-8"))["status"] == (
        "failed"
    )
    assert not (tmp_path / "state" / "unfreeze.state").exists()

    summary = json.loads(
        (tmp_path / "evidence" / "summary.json").read_text(encoding="utf-8")
    )
    assert summary["result"] == "failed"
    assert summary["steps"]["import"]["status"] == "ok"
    assert summary["steps"]["crawl"]["status"] == "failed"

    status = _run(["status"], env).stdout
    assert "crawl" in status and "failed" in status
    assert "unfreeze" in status and "pending" in status


def test_baseline_missing_stops_before_freeze(tmp_path: Path) -> None:
    env = _env(tmp_path)
    env.pop("CUTOVER_ALLOW_MANUAL_BASELINE")
    env["DALFK_DUMP"] = str(_write_fixtures(tmp_path)[0])

    failed = _run(["step", "baseline"], env, expected=2)
    assert "baseline export" in failed.stdout
    assert not Path(env["DALFK_ADMIN_FREEZE_FILE"]).exists()
    assert json.loads((tmp_path / "state" / "baseline.state").read_text("utf-8"))[
        "status"
    ] == "failed"
