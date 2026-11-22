"""Runner discipline: durable status, restart recovery, retry, audit rows.

The important invariants here are the ones a crash or a double-click would
break: status changes belong to the runner, a rejected upload leaves no job and
no file, a failed job keeps its source for retry, and an interrupted job is
requeued rather than stuck in ``processing``.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from app.models.catalog import Edition
from app.models.change_log import ChangeLog
from app.models.enums import IngestStatus, MediaKind, StockState
from app.models.ingest import IngestJob
from app.services import catalog
from app.services.media import errors, jobs, pipeline, validation
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from media_helpers import cover_image_bytes, media_settings, summary_pdf_bytes


@pytest.fixture
def edition(db_session: Session) -> Edition:
    book = catalog.create_book(db_session, title_ar="القانون المدني")
    return catalog.create_edition(
        db_session,
        book,
        slug="code-civil-2024",
        edition_number=4,
        price_centimes=12000,
        stock_state=StockState.AVAILABLE,
    )


def _events(session: Session) -> list[str]:
    return list(session.scalars(select(ChangeLog.event).order_by(ChangeLog.id)))


def _staged_files(settings) -> list[Path]:
    if not settings.ingest_staging_root.exists():
        return []
    return [path for path in settings.ingest_staging_root.iterdir() if path.is_file()]


def test_submit_stages_outside_media_and_writes_a_queued_audit_row(
    db_session: Session, edition: Edition, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    job = jobs.submit_ingest_job(
        db_session,
        edition=edition,
        media_kind="cover_front",
        filename="../../jacket.png",
        data=cover_image_bytes(),
        settings=settings,
        commit=True,
    )

    assert job.status is IngestStatus.PENDING
    assert job.attempts == 0
    assert job.source_filename == "jacket.png"
    assert job.source_path is not None
    staged = Path(job.source_path)
    assert staged.is_file()
    assert settings.media_root not in staged.parents
    assert "media_ingest_queued" in _events(db_session)


def test_oversize_upload_is_rejected_before_a_job_or_file_exists(
    db_session: Session, edition: Edition, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = media_settings(tmp_path)
    monkeypatch.setattr(validation, "MAX_IMAGE_BYTES", 10)

    with pytest.raises(errors.MediaError) as exc_info:
        jobs.submit_ingest_job(
            db_session,
            edition=edition,
            media_kind="cover_front",
            filename="huge.jpg",
            data=cover_image_bytes(),
            settings=settings,
        )

    assert exc_info.value.code == "image_too_large"
    assert db_session.scalar(select(func.count()).select_from(IngestJob)) == 0
    assert _staged_files(settings) == []


def test_wrong_type_upload_is_rejected_with_the_arabic_envelope(
    db_session: Session, edition: Edition, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    with pytest.raises(errors.MediaError) as exc_info:
        jobs.submit_ingest_job(
            db_session,
            edition=edition,
            media_kind="cover_front",
            filename="summary.pdf",
            data=summary_pdf_bytes(),
            settings=settings,
        )
    assert exc_info.value.code == "unsupported_type"
    assert "حدث خطأ" not in exc_info.value.message_ar
    assert db_session.scalar(select(func.count()).select_from(IngestJob)) == 0


def test_successful_ingest_sets_the_path_and_writes_one_audit_row(
    db_session: Session, edition: Edition, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    job = jobs.ingest_media(
        db_session,
        edition=edition,
        media_kind=MediaKind.COVER_FRONT,
        filename="front.png",
        data=cover_image_bytes(),
        settings=settings,
    )

    assert job.status is IngestStatus.DONE
    assert job.attempts == 1
    assert job.watermark_verified is True
    assert job.error_code is None
    assert job.result is not None
    assert job.source_path is None
    attached = edition.cover_front_path
    assert attached == job.result["primary_url"]
    assert attached is not None and attached.startswith("/media/books/")
    assert job.result["watermark_verified"] is True
    assert "media_ingested" in _events(db_session)
    assert "edition_media_updated" in _events(db_session)
    assert _staged_files(settings) == []

    status = jobs.job_status(job)
    assert status["status"] == "done"
    assert status["can_retry"] is False
    assert status["error"] is None


def test_corrupt_upload_fails_with_arabic_reason_and_keeps_source_for_retry(
    db_session: Session, edition: Edition, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    corrupt = b"\x89PNG\r\n\x1a\n" + b"broken" * 20
    job = jobs.ingest_media(
        db_session,
        edition=edition,
        media_kind="cover_front",
        filename="broken.png",
        data=corrupt,
        settings=settings,
    )

    assert job.status is IngestStatus.FAILED
    assert job.attempts == 1
    assert job.error_code == "corrupt_image"
    assert job.error_message_ar is not None
    assert "تعذّر" in job.error_message_ar
    assert "حدث خطأ" not in job.error_message_ar
    assert job.source_path is not None and Path(job.source_path).is_file()
    assert job.can_retry is True
    assert edition.cover_front_path is None
    assert "media_ingest_failed" in _events(db_session)
    assert not settings.media_root.exists() or not any(settings.media_root.rglob("*"))


def test_retry_reuses_the_staged_source_and_completes(
    db_session: Session, edition: Edition, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    corrupt = b"\x89PNG\r\n\x1a\n" + b"broken" * 20
    job = jobs.ingest_media(
        db_session,
        edition=edition,
        media_kind="cover_front",
        filename="broken.png",
        data=corrupt,
        settings=settings,
    )
    assert job.status is IngestStatus.FAILED

    # The staff member fixed the file at the same staging identity.
    assert job.source_path is not None
    Path(job.source_path).write_bytes(cover_image_bytes())

    jobs.retry_job(db_session, job)
    db_session.commit()
    assert job.status is IngestStatus.PENDING
    assert "media_ingest_retried" in _events(db_session)

    jobs.process_job(db_session, job, settings=settings)
    assert job.status is IngestStatus.DONE
    assert job.attempts == 2
    assert edition.cover_front_path is not None


def test_exhausted_retries_release_the_source_and_refuse_retry(
    db_session: Session, edition: Edition, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    corrupt = b"\x89PNG\r\n\x1a\n" + b"broken" * 20
    job = jobs.ingest_media(
        db_session,
        edition=edition,
        media_kind="cover_front",
        filename="broken.png",
        data=corrupt,
        settings=settings,
        max_attempts=1,
    )

    assert job.status is IngestStatus.FAILED
    assert job.source_path is None
    assert _staged_files(settings) == []
    with pytest.raises(errors.MediaError) as exc_info:
        jobs.retry_job(db_session, job)
    assert exc_info.value.code == "media_retry_exhausted"


def test_runner_is_the_only_status_writer(
    db_session: Session, edition: Edition, tmp_path: Path, db_engine
) -> None:
    settings = media_settings(tmp_path)
    job = jobs.submit_ingest_job(
        db_session,
        edition=edition,
        media_kind="cover_front",
        filename="front.png",
        data=cover_image_bytes(),
        settings=settings,
        commit=True,
    )
    observed: list[IngestStatus] = []

    def worker(spec: pipeline.MediaJobSpec) -> pipeline.MediaResult:
        # A separate session sees the committed 'processing' claim: the worker
        # itself never writes status, so it can only observe it.
        probe = Session(bind=db_engine)
        try:
            observed_status = probe.scalar(
                select(IngestJob.status).where(IngestJob.id == spec.job_id)
            )
            assert observed_status is not None
            observed.append(observed_status)
        finally:
            probe.close()
        return pipeline.process_media(spec)

    jobs.process_job(db_session, job, worker=worker, settings=settings)
    assert observed == [IngestStatus.PROCESSING]
    assert job.status is IngestStatus.DONE


def test_interrupted_processing_job_is_requeued_on_restart(
    db_session: Session, edition: Edition, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    job = jobs.submit_ingest_job(
        db_session,
        edition=edition,
        media_kind="cover_front",
        filename="front.png",
        data=cover_image_bytes(),
        settings=settings,
        commit=True,
    )
    job.status = IngestStatus.PROCESSING
    job.attempts = 1
    db_session.commit()

    assert jobs.recover_interrupted_jobs(db_session) == 1
    assert job.status is IngestStatus.PENDING
    assert "media_ingest_recovered" in _events(db_session)

    outcome = jobs.run_pending_jobs(db_session, settings=settings)
    assert outcome == jobs.BatchOutcome(processed=1, done=1, failed=0)
    assert job.status is IngestStatus.DONE


def test_interrupted_job_out_of_attempts_fails_cleanly(
    db_session: Session, edition: Edition, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    job = jobs.submit_ingest_job(
        db_session,
        edition=edition,
        media_kind="cover_front",
        filename="front.png",
        data=cover_image_bytes(),
        settings=settings,
        max_attempts=1,
        commit=True,
    )
    job.status = IngestStatus.PROCESSING
    job.attempts = 1
    db_session.commit()

    jobs.recover_interrupted_jobs(db_session)
    assert job.status is IngestStatus.FAILED
    assert job.error_code == "media_ingest_interrupted"
    assert job.source_path is None


def test_batch_processes_cover_and_summary_without_crossing_sessions(
    db_session: Session, edition: Edition, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    jobs.submit_ingest_job(
        db_session,
        edition=edition,
        media_kind="cover_front",
        filename="front.png",
        data=cover_image_bytes(),
        settings=settings,
        commit=True,
    )
    jobs.submit_ingest_job(
        db_session,
        edition=edition,
        media_kind="summary",
        filename="summary.pdf",
        data=summary_pdf_bytes(),
        settings=settings,
        commit=True,
    )

    outcome = jobs.run_pending_jobs(db_session, limit=5, settings=settings)
    assert outcome.processed == 2
    assert outcome.done == 2
    assert outcome.failed == 0
    assert edition.cover_front_path is not None
    assert edition.summary_path is not None
    assert edition.summary_path.endswith(".pdf")


def test_job_status_failure_carries_the_full_arabic_envelope(
    db_session: Session, edition: Edition, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    job = jobs.ingest_media(
        db_session,
        edition=edition,
        media_kind="cover_front",
        filename="broken.png",
        data=b"\xff\xd8\xff" + b"not really" * 20,
        settings=settings,
    )
    payload = jobs.job_status(job)
    assert payload["status"] == "failed"
    assert payload["can_retry"] is True
    assert payload["error"]["code"] == "corrupt_image"
    assert payload["error"]["cause_ar"]
    assert payload["error"]["next_step_ar"]


def test_media_path_cannot_be_attached_without_verification(
    db_session: Session, edition: Edition
) -> None:
    with pytest.raises(catalog.CatalogError) as exc_info:
        catalog.set_media_path(
            db_session,
            edition,
            "cover_front",
            "/media/books/1/cover-front.0123456789abcdef.webp",
            hash_value="0123456789abcdef",
            watermark_verified=False,
        )
    assert exc_info.value.code == "media_not_watermarked"



