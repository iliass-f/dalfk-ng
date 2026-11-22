"""The monthly 5% audit: sampling, independent verification, logged results.

The audit is the second pair of eyes NFR-8 promises. These tests prove it sees
only published assets, samples at the configured rate, catches a deleted or
de-watermarked file, and leaves a machine-readable result for the admin.
"""

from __future__ import annotations

import random
from pathlib import Path

from app.models.catalog import Edition
from app.models.change_log import ChangeLog
from app.models.enums import StockState
from app.services import catalog
from app.services.media import audit, jobs, scheduler
from sqlalchemy import select
from sqlalchemy.orm import Session

from media_helpers import cover_image_bytes, media_settings, summary_pdf_bytes


def _edition(db_session: Session, index: int, *, published: bool = True) -> Edition:
    book = catalog.create_book(db_session, title_ar=f"كتاب {index}")
    edition = catalog.create_edition(
        db_session,
        book,
        slug=f"book-{index}",
        edition_number=1,
        price_centimes=7000,
        stock_state=StockState.AVAILABLE,
    )
    if published:
        catalog.publish_edition(db_session, edition)
    return edition


def _ingest_cover(db_session: Session, edition: Edition, settings, data: bytes | None = None) -> str:
    job = jobs.ingest_media(
        db_session,
        edition=edition,
        media_kind="cover_front",
        filename="front.png",
        data=data or cover_image_bytes(720, 1080),
        settings=settings,
    )
    assert job.result is not None
    return str(job.result["primary_url"])


def test_audit_samples_only_published_assets_and_logs_the_result(
    db_session: Session, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    first = _edition(db_session, 1)
    second = _edition(db_session, 2)
    draft = _edition(db_session, 3, published=False)
    _ingest_cover(db_session, first, settings)
    _ingest_cover(db_session, second, settings)
    _ingest_cover(db_session, draft, settings)  # must not be audited

    report = audit.run_audit(
        db_session,
        media_root=settings.media_root,
        sample_percent=100,
        rng=random.Random(7),
    )

    assert report.published_assets == 2
    assert report.checked == 2
    assert report.passed == 2
    assert report.missing == ()

    summary = db_session.scalars(
        select(ChangeLog).where(ChangeLog.event == "media_audit_completed")
    ).one()
    assert summary.payload == {
        "published_assets": 2,
        "sample_percent": 100,
        "sample_size": 2,
        "checked": 2,
        "missing": 0,
    }

    latest = audit.latest_audit(db_session)
    assert latest is not None
    assert latest["published_assets"] == 2
    assert latest["missing"] == 0


def test_audit_catches_a_deleted_asset(db_session: Session, tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    edition = _edition(db_session, 1)
    url = _ingest_cover(db_session, edition, settings)
    (settings.media_root / url.removeprefix("/media/")).unlink()

    report = audit.run_audit(db_session, media_root=settings.media_root, sample_percent=100)

    assert report.checked == 1
    assert report.passed == 0
    assert report.missing_count == 1
    assert report.missing[0].url == url
    failed = db_session.scalars(
        select(ChangeLog).where(ChangeLog.event == "media_check_failed")
    ).one()
    assert failed.payload["path"] == url
    assert failed.payload["media_kind"] == "cover_front"


def test_audit_catches_a_stored_file_whose_mark_was_removed(
    db_session: Session, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    edition = _edition(db_session, 1)
    url = _ingest_cover(db_session, edition, settings)
    # Replace the served file with the clean source at the same URL.
    (settings.media_root / url.removeprefix("/media/")).write_bytes(cover_image_bytes(720, 1080))

    report = audit.run_audit(db_session, media_root=settings.media_root, sample_percent=100)
    assert report.missing_count == 1


def test_audit_covers_summary_pdfs(db_session: Session, tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    edition = _edition(db_session, 1)
    job = jobs.ingest_media(
        db_session,
        edition=edition,
        media_kind="summary",
        filename="summary.pdf",
        data=summary_pdf_bytes(pages=2),
        settings=settings,
    )
    assert job.status.value == "done"

    report = audit.run_audit(db_session, media_root=settings.media_root, sample_percent=100)
    assert report.checked == 1
    assert report.passed == 1


def test_sample_rate_is_five_percent_rounded_up(
    db_session: Session, tmp_path: Path, monkeypatch
) -> None:
    settings = media_settings(tmp_path)
    fake = audit.AssetRef(
        edition_id=1,
        book_id=1,
        kind=audit.MediaKind.COVER_FRONT,
        url="/media/books/1/cover-front.0123456789abcdef.webp",
    )
    monkeypatch.setattr(audit, "published_assets", lambda session: [fake] * 100)
    monkeypatch.setattr(audit, "verify_asset", lambda media_root, ref: True)

    report = audit.run_audit(
        db_session,
        media_root=settings.media_root,
        sample_percent=5,
        rng=random.Random(3),
    )
    assert report.sample_size == 5
    assert report.checked == 5
    assert report.passed == 5


def test_empty_catalog_is_an_honest_zero_result(db_session: Session, tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    report = audit.run_audit(db_session, media_root=settings.media_root)

    assert report.published_assets == 0
    assert report.sample_size == 0
    summary = db_session.scalars(
        select(ChangeLog).where(ChangeLog.event == "media_audit_completed")
    ).one()
    assert summary.payload["published_assets"] == 0
    assert summary.payload["missing"] == 0


def test_scheduler_registers_the_monthly_audit(tmp_path: Path) -> None:
    settings = media_settings(tmp_path).model_copy(update={"media_audit_enabled": True})
    scheduler_instance = scheduler.create_scheduler(settings)

    job = scheduler_instance.get_job(scheduler.AUDIT_JOB_ID)
    assert job is not None
    assert "day='1'" in str(job.trigger)
    assert "hour='3'" in str(job.trigger)
