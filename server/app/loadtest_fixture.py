"""Coincidence fixture for the Story-4.5 load test (rehearsal stack only).

Enqueues a genuinely large summary scan through the **real** ingest pipeline
(content sniff → watermark → Ghostscript downsample → hash-versioned store) and
appends a change-log row so the builder wants a full Node rebuild. The builder
defers while ingest is active, then rebuilds — the dangerous coincidence the
1 GB droplet must survive.

Run **inside the app container** on a rehearsal stack, never against the live
production catalog: the fixture replaces one published edition's summary asset
as a side effect of exercising the same path staff uploads use.

    docker compose exec -T app uv run --no-sync python -m app.loadtest_fixture
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from io import BytesIO

import pikepdf
from sqlalchemy import select

from app.db import session_scope
from app.models.catalog import Edition
from app.models.enums import IngestStatus
from app.models.ingest import IngestJob
from app.services import change_log
from app.services.media import jobs as media_jobs

# The coincidence gate stresses the REAL worst case, not a fiction: the
# largest actual summary in the migrated catalog is 17 pages (book 863,
# 3.4 MB, measured 2026-11-23). The owner confirmed summaries never
# exceed ~20 pages. Override with --pages / LOADTEST_PAGES if a future
# catalog ever grows a larger one.
DEFAULT_PAGES = 17


def build_large_summary(pages: int) -> bytes:
    """A multi-hundred-page PDF: enough Ghostscript/watermark work to overlap."""
    pdf = pikepdf.new()
    font = pikepdf.Dictionary(
        Type=pikepdf.Name("/Font"),
        Subtype=pikepdf.Name("/Type1"),
        BaseFont=pikepdf.Name("/Helvetica"),
    )
    for index in range(pages):
        page = pdf.add_blank_page(page_size=(595, 842))
        page.Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
        lines = "\n".join(
            f"BT /F1 11 Tf 48 {800 - row * 18} Td "
            f"(Load-test summary - page {index + 1}, line {row + 1}) Tj ET"
            for row in range(40)
        )
        page.Contents = pdf.make_stream(lines.encode("ascii"))
    buffer = BytesIO()
    pdf.save(buffer)
    return buffer.getvalue()


def _published_edition() -> Edition:
    with session_scope() as session:
        edition = session.scalars(
            select(Edition)
            .where(Edition.is_published.is_(True))
            .order_by(Edition.id.desc())
            .limit(1)
        ).first()
        if edition is None:
            raise SystemExit("no published edition exists; seed the rehearsal stack first")
        session.expunge(edition)
        return edition


def _wait_for_job(job_id: int, timeout: float) -> str:
    deadline = time.monotonic() + max(1.0, timeout)
    status = "pending"
    while time.monotonic() < deadline:
        with session_scope() as session:
            job = session.get(IngestJob, job_id)
            status = job.status.value if job is not None else "missing"
        if status in {IngestStatus.DONE.value, IngestStatus.FAILED.value}:
            return status
        time.sleep(2)
    return status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.loadtest_fixture",
        description="Enqueue a large summary ingest + rebuild trigger (rehearsal only).",
    )
    parser.add_argument("--pages", type=int, default=DEFAULT_PAGES)
    parser.add_argument("--timeout", type=float, default=600.0)
    parser.add_argument(
        "--no-wait",
        action="store_true",
        help="return after enqueueing (the trigger wrapper waits instead)",
    )
    arguments = parser.parse_args(argv)

    edition = _published_edition()
    data = build_large_summary(arguments.pages)
    with session_scope() as session:
        attached = session.get(Edition, edition.id)
        if attached is None:
            raise SystemExit(f"edition {edition.id} disappeared")
        job = media_jobs.submit_ingest_job(
            session,
            edition=attached,
            media_kind="summary",
            filename=f"load-test-summary-{arguments.pages}p.pdf",
            data=data,
            commit=True,
        )
        job_id = int(job.id or 0)
        # Any new history row moves the builder's revision; the builder defers
        # while ingestActive is true, so the rebuild lands after this scan.
        change_log.append(
            session,
            "load_test_started",
            book_id=attached.book_id,
            edition_id=attached.id,
            payload={"job_id": job_id, "pages": arguments.pages, "bytes": len(data)},
        )

    payload: dict[str, object] = {
        "jobId": job_id,
        "editionId": edition.id,
        "pages": arguments.pages,
        "bytes": len(data),
        "ingestCompleted": False,
    }
    if not arguments.no_wait:
        status = _wait_for_job(job_id, arguments.timeout)
        payload["status"] = status
        payload["ingestCompleted"] = status == IngestStatus.DONE.value

    print(json.dumps(payload, ensure_ascii=False))
    return 0 if payload["ingestCompleted"] or arguments.no_wait else 1


if __name__ == "__main__":
    sys.exit(main())
