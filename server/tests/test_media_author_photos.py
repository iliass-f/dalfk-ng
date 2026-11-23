"""Story 1.14 — author portraits use the one pipeline without the seal.

A portrait is not a cover: it is validated, metadata-stripped and resized by
the same image pipeline, stored under ``/media/authors/{id}/`` as the distinct
``author_photo`` kind, and never watermarked. The audit still checks that every
stored portrait exists and decodes — existence, not the (inapplicable) mark.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from app.models.catalog import Author
from app.models.change_log import ChangeLog
from app.models.enums import IngestStatus, MediaKind
from app.models.ingest import IngestJob
from app.services import catalog
from app.services.media import audit, errors, jobs, storage
from PIL import Image
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from media_helpers import cover_image_bytes, media_settings, summary_pdf_bytes


def _author(session: Session) -> Author:
    return catalog.create_author(
        session, slug="legacy-author-10", name_ar="عبد الله المرابط"
    )


def test_author_photo_flows_through_the_pipeline_without_the_seal(
    db_session: Session, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    author = _author(db_session)

    job = jobs.ingest_author_photo(
        db_session,
        author=author,
        filename="portrait.jpg",
        data=cover_image_bytes(1200, 1600),
        settings=settings,
    )

    assert job.status is IngestStatus.DONE
    assert job.media_kind is MediaKind.AUTHOR_PHOTO
    assert job.watermark_verified is False
    assert job.result is not None
    assert job.result["watermark_verified"] is False
    assert job.result["verified"] is True

    assert author.photo_path is not None
    assert author.photo_path.startswith("/media/authors/")
    assert author.photo_path.endswith(".webp")
    stored = settings.media_root / storage.url_to_relative(author.photo_path)
    assert stored.is_file()
    with Image.open(stored) as image:
        assert image.format == "WEBP"

    variants = job.result["variants"]
    assert {variant["width"] for variant in variants if variant["format"] == "webp"} >= {
        360,
        640,
        1024,
    }
    assert all(
        variant["url"].startswith("/media/authors/") for variant in variants
    )

    ingested = db_session.scalars(
        select(ChangeLog)
        .where(ChangeLog.event == "media_ingested")
        .order_by(ChangeLog.id)
    ).all()
    assert len(ingested) == 1
    assert ingested[0].payload["media_kind"] == "author_photo"
    assert ingested[0].payload["author_id"] == author.id
    assert ingested[0].payload["watermark_verified"] is False
    assert ingested[0].payload["verified"] is True


def test_author_photo_rejects_non_images_before_storing(
    db_session: Session, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    author = _author(db_session)

    with pytest.raises(errors.MediaError) as exc_info:
        jobs.ingest_author_photo(
            db_session,
            author=author,
            filename="summary.pdf",
            data=summary_pdf_bytes(),
            settings=settings,
        )

    assert exc_info.value.code == "unsupported_type"
    assert db_session.scalar(select(func.count()).select_from(IngestJob)) == 0
    assert author.photo_path is None


def test_author_photo_is_idempotent(db_session: Session, tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    author = _author(db_session)
    data = cover_image_bytes(1200, 1600)

    first = jobs.ingest_author_photo(
        db_session, author=author, filename="a.jpg", data=data, settings=settings
    )
    first_url = author.photo_path
    second = jobs.ingest_author_photo(
        db_session, author=author, filename="a.jpg", data=data, settings=settings
    )

    assert first.status is IngestStatus.DONE
    assert second.status is IngestStatus.DONE
    assert author.photo_path == first_url
    report = audit.run_audit(
        db_session, media_root=settings.media_root, sample_percent=100
    )
    assert report.published_assets == 1
    assert report.passed == 1


def test_audit_checks_author_photos_for_existence_not_watermark(
    db_session: Session, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    author = _author(db_session)
    jobs.ingest_author_photo(
        db_session,
        author=author,
        filename="portrait.jpg",
        data=cover_image_bytes(1200, 1600),
        settings=settings,
    )
    assert author.photo_path is not None
    url = author.photo_path

    passing = audit.run_audit(
        db_session, media_root=settings.media_root, sample_percent=100
    )
    assert passing.published_assets == 1
    assert passing.checked == 1
    assert passing.passed == 1
    assert passing.missing == ()

    (settings.media_root / storage.url_to_relative(url)).unlink()
    failing = audit.run_audit(
        db_session, media_root=settings.media_root, sample_percent=100
    )
    assert failing.missing_count == 1
    assert failing.missing[0].kind is MediaKind.AUTHOR_PHOTO
    failed = db_session.scalars(
        select(ChangeLog).where(ChangeLog.event == "media_check_failed")
    ).one()
    assert failed.payload["media_kind"] == "author_photo"
    assert failed.payload["author_id"] == author.id


def test_background_runner_processes_author_photo_jobs(
    db_session: Session, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    author = _author(db_session)
    jobs.submit_author_photo_job(
        db_session,
        author=author,
        filename="portrait.jpg",
        data=cover_image_bytes(1200, 1600),
        settings=settings,
        commit=True,
    )

    outcome = jobs.run_pending_jobs(db_session, settings=settings)

    assert outcome == jobs.BatchOutcome(processed=1, done=1, failed=0)
    assert author.photo_path is not None
    assert author.photo_path.startswith("/media/authors/")


def test_author_photo_cannot_be_attached_without_pipeline_verification(
    db_session: Session,
) -> None:
    author = _author(db_session)

    with pytest.raises(catalog.CatalogError) as exc_info:
        catalog.set_author_photo(
            db_session,
            author,
            "/media/authors/10/photo.0123456789abcdef.webp",
            hash_value="0123456789abcdef",
            verified=False,
        )
    assert exc_info.value.code == "author_photo_not_verified"
