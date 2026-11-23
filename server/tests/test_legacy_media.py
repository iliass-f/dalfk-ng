"""Story 3.2 — legacy media flows through the same watermarking pipeline."""

from __future__ import annotations

from pathlib import Path

from app.models.catalog import Edition
from app.models.ingest import IngestJob
from migration.import_legacy import run_import
from migration.import_media import run_media_import
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from media_helpers import cover_image_bytes, media_settings, summary_pdf_bytes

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

BOOKS = """COPY public.books_book (id, title, isbn, edition, description, price, y_dimension, x_dimension, pages, is_published, is_available, date_published, category_id, publisher_id, front_image, back_image, summary) FROM stdin;
1\tالقانون المدني المغربي\t9789954120193\t2024\t<p>شرح.</p>\t100.00\t24\t17\t610\tt\tt\t2020\t1\t4\tphotos/front1.png\tphotos/back1.png\tsummaries/s1.pdf
2\tTRAITE DE PROCÉDURE PÉNALE\t9789920391481\t2020\t<p>Texte.</p>\t150.50\t24\t17\t560\tt\tt\t2019\t1\t4\tphotos/front2.png\tphotos/back2-missing.png\tsummaries/s2.jpg
3\tقانون الشغل — مسودة\t2020PE0002\t2021\t<p>مسودة.</p>\t65.00\t24\t17\t198\tf\tt\t2021\t1\t4\tphotos/front3.png\tphotos/back3.png\t\\N
4\tكتاب بمسار غير آمن\t\\N\t2020\t<p>مسار.</p>\t70.00\t24\t17\t100\tt\tt\t2020\t1\t4\t../outside.png\t\\N\t\\N
\\.
"""

BOOK_AUTHORS = """COPY public.books_book_authors (id, book_id, author_id) FROM stdin;
1\t1\t10
\\.
"""


def _write_dump(path: Path) -> Path:
    path.write_text(
        "\n".join([CATEGORIES, AUTHORS, PUBLISHERS, BOOKS, BOOK_AUTHORS]),
        encoding="utf-8",
    )
    return path


def _write_media(root: Path) -> None:
    (root / "photos").mkdir(parents=True)
    (root / "summaries").mkdir(parents=True)
    (root / "photos" / "front1.png").write_bytes(cover_image_bytes())
    (root / "photos" / "back1.png").write_bytes(cover_image_bytes())
    (root / "photos" / "front2.png").write_bytes(cover_image_bytes())
    (root / "photos" / "front3.png").write_bytes(cover_image_bytes())
    (root / "photos" / "back3.png").write_bytes(cover_image_bytes())
    (root / "summaries" / "s1.pdf").write_bytes(summary_pdf_bytes(pages=2))
    # A legacy "summary" that is actually a JPEG: reported, never ingested.
    (root / "summaries" / "s2.jpg").write_bytes(cover_image_bytes())


def _prepare_catalog(dump: Path, session: Session) -> None:
    report = run_import(dump, session=session, dry_run=False)
    session.commit()
    assert report.skipped == []


def test_media_dry_run_accounts_for_every_asset(tmp_path: Path, db_session: Session) -> None:
    dump = _write_dump(tmp_path / "dump.sql")
    root = tmp_path / "legacy-media"
    _write_media(root)
    _prepare_catalog(dump, db_session)

    report = run_media_import(dump, root, session=db_session, dry_run=True)

    assert report.source_counts == {
        "books": 4,
        "front": 4,
        "back": 3,
        "summary": 2,
    }
    assert report.migrated == {"front": 3, "back": 2, "summary": 1}
    reasons = {(item.legacy_id, item.kind): item.reason for item in report.skipped}
    assert "escapes" in reasons[(4, "front")]
    assert reasons[(2, "back")] == "source media file is missing"
    assert reasons[(2, "summary")] == "summary scan is not a PDF"
    assert len(report.skipped) == 3
    assert all(item["ok"] for item in report.reconciliation.values())
    assert report.nfr8["audit"] is None

    # Nothing written to the catalog or media volume in dry-run.
    for edition in db_session.scalars(select(Edition)).all():
        assert edition.cover_front_path is None
        assert edition.cover_back_path is None
        assert edition.summary_path is None
    assert not (tmp_path / "media").exists()


def test_apply_ingests_through_the_pipeline_and_reconciles(
    tmp_path: Path, db_session: Session
) -> None:
    dump = _write_dump(tmp_path / "dump.sql")
    root = tmp_path / "legacy-media"
    _write_media(root)
    _prepare_catalog(dump, db_session)
    settings = media_settings(tmp_path)

    report = run_media_import(
        dump,
        root,
        session=db_session,
        settings=settings,
        dry_run=False,
    )
    db_session.commit()

    assert report.migrated == {"front": 3, "back": 2, "summary": 1}
    assert len(report.skipped) == 3
    assert all(item["ok"] for item in report.reconciliation.values())
    assert report.nfr8["watermarksVerified"] == 6
    assert report.nfr8["summaryCount"] == 1
    assert report.nfr8["summaryMedianBytes"] is not None
    assert report.nfr8["summaryMedianOk"] is True
    assert report.nfr8["audit"] is not None
    assert report.nfr8["audit"]["checked"] == 4
    assert report.nfr8["audit"]["passed"] == 4
    assert report.nfr8["audit"]["missing"] == 0

    session = db_session
    first = session.scalar(select(Edition).where(Edition.slug.like("legacy-1%")))
    assert first is not None
    assert first.cover_front_path and first.cover_front_path.startswith("/media/")
    assert first.cover_back_path and first.cover_back_path.startswith("/media/")
    assert first.summary_path and first.summary_path.startswith("/media/")

    second = session.scalar(select(Edition).where(Edition.slug.like("legacy-2%")))
    assert second is not None
    assert second.cover_front_path is not None
    assert second.cover_back_path is None
    assert second.summary_path is None

    draft = session.scalar(select(Edition).where(Edition.slug.like("legacy-3%")))
    assert draft is not None
    assert draft.cover_front_path is not None
    assert draft.cover_back_path is not None

    jobs = session.scalars(select(IngestJob)).all()
    assert len(jobs) == 6
    assert all(job.watermark_verified for job in jobs)

    again = run_media_import(
        dump,
        root,
        session=db_session,
        settings=settings,
        dry_run=False,
        run_audit=False,
    )
    db_session.commit()
    assert again.migrated == {}
    assert again.already_present == {"front": 3, "back": 2, "summary": 1}
    assert all(item["ok"] for item in again.reconciliation.values())
    assert int(session.scalar(select(func.count(IngestJob.id))) or 0) == 6


def test_media_import_reports_missing_catalog_editions(
    tmp_path: Path, db_session: Session
) -> None:
    dump = _write_dump(tmp_path / "dump.sql")
    root = tmp_path / "legacy-media"
    _write_media(root)
    settings = media_settings(tmp_path)

    report = run_media_import(
        dump,
        root,
        session=db_session,
        settings=settings,
        dry_run=False,
        run_audit=False,
    )

    reasons = [item.reason for item in report.skipped]
    assert reasons.count("edition not imported (run the catalog import first)") == 6
    assert len(report.skipped) == 9
    assert all(item["ok"] for item in report.reconciliation.values())
