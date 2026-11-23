"""The durable job runner around :mod:`app.services.media.pipeline` (Story 1.3).

Lifecycle::

    submit (validate + stage)  →  pending
    claim (atomic UPDATE)      →  processing, attempts += 1
    worker (CPU-only)          →  done   | failed (retry available)

One writer: only this module changes ``ingest_jobs.status``. The CPU worker
returns a :class:`~app.services.media.pipeline.MediaResult`; the runner then
commits the status, the edition's asset URL and the ``change_log`` audit row in
one transaction. A crash between claim and commit leaves ``processing``, which
:func:`recover_interrupted_jobs` requeues at startup — retries are safe because
assets are content-hash-named and written atomically.

Failed jobs keep their staged source until retries are exhausted, so a retry
does not require the staff member to re-upload.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import logging
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models.base import utc_now
from app.models.catalog import Author, Edition
from app.models.enums import IngestStatus, MediaKind
from app.models.ingest import IngestJob
from app.models.site import SiteAsset
from app.services import catalog, change_log
from app.services.media import errors, pipeline, storage, validation

logger = logging.getLogger(__name__)

Worker = Callable[[pipeline.MediaJobSpec], pipeline.MediaResult]

_SUFFIXES: dict[str, str] = {"jpeg": "jpg", "png": "png", "webp": "webp", "pdf": "pdf"}


@dataclass(frozen=True)
class BatchOutcome:
    processed: int
    done: int
    failed: int


def _settings(settings: Settings | None) -> Settings:
    return settings or get_settings()


def submit_ingest_job(
    session: Session,
    *,
    edition: Edition,
    media_kind: MediaKind | str,
    filename: str,
    data: bytes,
    actor_id: int | None = None,
    settings: Settings | None = None,
    max_attempts: int = 3,
    commit: bool = False,
) -> IngestJob:
    """Validate, stage and enqueue one upload. Stores nothing on rejection."""
    if edition.id is None:
        raise catalog.CatalogError(
            "لم تُحفظ الطبعة بعد. احفظها أولًا ثم ارفع الملف.",
            code="edition_not_persisted",
        )
    kind = MediaKind(media_kind)
    if kind is MediaKind.AUTHOR_PHOTO:
        raise ValueError("author portraits use submit_author_photo_job")
    if kind is MediaKind.BRAND_PHOTO:
        raise ValueError("brand photos use submit_brand_photo_job")
    # Raises the Arabic envelope before any byte reaches disk.
    sniffed = validation.validate_upload(kind, data)

    config = _settings(settings)
    staged = storage.stage_upload(
        config.ingest_staging_root, data, suffix=_SUFFIXES[sniffed]
    )

    try:
        job = IngestJob(
            edition_id=edition.id,
            media_kind=kind,
            status=IngestStatus.PENDING,
            source_filename=Path(filename).name[:255] or f"upload.{_SUFFIXES[sniffed]}",
            source_path=str(staged),
            source_size_bytes=len(data),
            source_sha256=hashlib.sha256(data).hexdigest(),
            attempts=0,
            max_attempts=max(1, max_attempts),
            actor_id=actor_id,
        )
        session.add(job)
        session.flush()
        change_log.append(
            session,
            "media_ingest_queued",
            actor_id=actor_id,
            book_id=edition.book_id,
            edition_id=edition.id,
            payload={
                "job_id": job.id,
                "media_kind": kind.value,
                "source_bytes": len(data),
            },
        )
        if commit:
            session.commit()
        return job
    except Exception:
        storage.remove_if_present(staged)
        raise


def submit_author_photo_job(
    session: Session,
    *,
    author: Author,
    filename: str,
    data: bytes,
    actor_id: int | None = None,
    settings: Settings | None = None,
    max_attempts: int = 3,
    commit: bool = False,
) -> IngestJob:
    """Validate, stage and enqueue one author portrait (Story 1.14).

    Same submission gate as a cover upload — content sniffing, size cap,
    staging outside the served volume — but the job targets ``author_id``
    instead of an edition and carries the ``author_photo`` kind.
    """
    if author.id is None:
        raise catalog.CatalogError(
            "لم يُحفظ المؤلف بعد. احفظه أولًا ثم ارفع الصورة.",
            code="author_not_persisted",
        )
    kind = MediaKind.AUTHOR_PHOTO
    sniffed = validation.validate_upload(kind, data)

    config = _settings(settings)
    staged = storage.stage_upload(
        config.ingest_staging_root, data, suffix=_SUFFIXES[sniffed]
    )

    try:
        job = IngestJob(
            edition_id=None,
            author_id=author.id,
            media_kind=kind,
            status=IngestStatus.PENDING,
            source_filename=Path(filename).name[:255] or f"portrait.{_SUFFIXES[sniffed]}",
            source_path=str(staged),
            source_size_bytes=len(data),
            source_sha256=hashlib.sha256(data).hexdigest(),
            attempts=0,
            max_attempts=max(1, max_attempts),
            actor_id=actor_id,
        )
        session.add(job)
        session.flush()
        change_log.append(
            session,
            "media_ingest_queued",
            actor_id=actor_id,
            payload={
                "job_id": job.id,
                "media_kind": kind.value,
                "author_id": author.id,
                "source_bytes": len(data),
            },
        )
        if commit:
            session.commit()
        return job
    except Exception:
        storage.remove_if_present(staged)
        raise


def submit_brand_photo_job(
    session: Session,
    *,
    asset_key: str,
    filename: str,
    data: bytes,
    actor_id: int | None = None,
    settings: Settings | None = None,
    max_attempts: int = 3,
    commit: bool = False,
) -> IngestJob:
    """Validate, stage and enqueue one site brand photo (Story 1.17).

    Same submission gate as every other upload — content sniffing, size cap,
    staging outside the served volume — but the target is the stable
    ``site_assets.key``, never an edition or an author.
    """
    key = asset_key.strip()
    if not key or len(key) > 60:
        raise catalog.CatalogError(
            "مفتاح الصورة غير صالح.",
            code="site_asset_key_invalid",
        )
    kind = MediaKind.BRAND_PHOTO
    sniffed = validation.validate_upload(kind, data)

    config = _settings(settings)
    staged = storage.stage_upload(
        config.ingest_staging_root, data, suffix=_SUFFIXES[sniffed]
    )

    try:
        job = IngestJob(
            edition_id=None,
            author_id=None,
            site_asset_key=key,
            media_kind=kind,
            status=IngestStatus.PENDING,
            source_filename=Path(filename).name[:255] or f"brand.{_SUFFIXES[sniffed]}",
            source_path=str(staged),
            source_size_bytes=len(data),
            source_sha256=hashlib.sha256(data).hexdigest(),
            attempts=0,
            max_attempts=max(1, max_attempts),
            actor_id=actor_id,
        )
        session.add(job)
        session.flush()
        change_log.append(
            session,
            "media_ingest_queued",
            actor_id=actor_id,
            payload={
                "job_id": job.id,
                "media_kind": kind.value,
                "site_asset_key": key,
                "source_bytes": len(data),
            },
        )
        if commit:
            session.commit()
        return job
    except Exception:
        storage.remove_if_present(staged)
        raise


def _claim(session: Session, job: IngestJob) -> bool:
    """Atomically move pending → processing, then commit the claim."""
    if job.id is None:
        return False
    result = session.execute(
        update(IngestJob)
        .where(IngestJob.id == job.id, IngestJob.status == IngestStatus.PENDING)
        .values(
            status=IngestStatus.PROCESSING,
            attempts=IngestJob.attempts + 1,
            started_at=utc_now(),
            error_code=None,
            error_message_ar=None,
            finished_at=None,
        )
        .execution_options(synchronize_session="fetch")
    )
    session.commit()
    session.refresh(job)
    return getattr(result, "rowcount", 0) == 1


def _spec(job: IngestJob, edition: Edition, config: Settings) -> pipeline.MediaJobSpec:
    if job.id is None or edition.id is None or not job.source_path:
        raise errors.INTERNAL_ERROR
    return pipeline.MediaJobSpec(
        job_id=job.id,
        edition_id=edition.id,
        book_id=edition.book_id,
        kind=job.media_kind,
        source_path=job.source_path,
        media_root=str(config.media_root),
        ghostscript_binary=config.ghostscript_binary,
    )


def _author_spec(
    job: IngestJob, author: Author, config: Settings
) -> pipeline.MediaJobSpec:
    if job.id is None or author.id is None or not job.source_path:
        raise errors.INTERNAL_ERROR
    return pipeline.MediaJobSpec(
        job_id=job.id,
        author_id=author.id,
        kind=job.media_kind,
        source_path=job.source_path,
        media_root=str(config.media_root),
        ghostscript_binary=config.ghostscript_binary,
    )


def _brand_spec(job: IngestJob, config: Settings) -> pipeline.MediaJobSpec:
    if job.id is None or not job.site_asset_key or not job.source_path:
        raise errors.INTERNAL_ERROR
    return pipeline.MediaJobSpec(
        job_id=job.id,
        site_asset_key=job.site_asset_key,
        kind=job.media_kind,
        source_path=job.source_path,
        media_root=str(config.media_root),
        ghostscript_binary=config.ghostscript_binary,
    )


def _apply_success(
    session: Session,
    job: IngestJob,
    edition: Edition,
    result: pipeline.MediaResult,
) -> None:
    assert result.primary_url and result.hash  # worker contract
    catalog.set_media_path(
        session,
        edition,
        job.media_kind,
        result.primary_url,
        hash_value=result.hash,
        watermark_verified=result.watermark_verified,
        actor_id=job.actor_id,
    )
    job.status = IngestStatus.DONE
    job.finished_at = utc_now()
    job.result = result.result_payload
    job.watermark_verified = result.watermark_verified
    job.error_code = None
    job.error_message_ar = None
    staged_path = job.source_path
    job.source_path = None

    change_log.append(
        session,
        "media_ingested",
        actor_id=job.actor_id,
        book_id=edition.book_id,
        edition_id=edition.id,
        payload={
            "job_id": job.id,
            "media_kind": job.media_kind.value,
            "hash": result.hash,
            "bytes": result.byte_size or 0,
            "watermark_verified": result.watermark_verified,
            "ghostscript_applied": result.ghostscript_applied,
        },
    )
    session.commit()
    # Commit first: a failed commit must leave the source available for retry.
    storage.remove_if_present(staged_path)


def _apply_author_success(
    session: Session,
    job: IngestJob,
    author: Author,
    result: pipeline.MediaResult,
) -> None:
    assert result.primary_url and result.hash and result.verified  # worker contract
    catalog.set_author_photo(
        session,
        author,
        result.primary_url,
        hash_value=result.hash,
        verified=result.verified,
        actor_id=job.actor_id,
    )
    job.status = IngestStatus.DONE
    job.finished_at = utc_now()
    job.result = result.result_payload
    job.watermark_verified = False
    job.error_code = None
    job.error_message_ar = None
    staged_path = job.source_path
    job.source_path = None

    change_log.append(
        session,
        "media_ingested",
        actor_id=job.actor_id,
        payload={
            "job_id": job.id,
            "media_kind": job.media_kind.value,
            "author_id": author.id,
            "hash": result.hash,
            "bytes": result.byte_size or 0,
            # An author portrait is a distinct kind: the seal never applies,
            # but the stored image was reopened and verified by the pipeline.
            "watermark_applied": False,
            "watermark_verified": False,
            "verified": result.verified,
        },
    )
    session.commit()
    storage.remove_if_present(staged_path)


def _apply_brand_success(
    session: Session,
    job: IngestJob,
    result: pipeline.MediaResult,
) -> None:
    assert result.primary_url and result.hash and result.verified  # worker contract
    assert job.site_asset_key  # submission contract
    asset = session.get(SiteAsset, job.site_asset_key)
    if asset is None:
        asset = SiteAsset(key=job.site_asset_key)
        session.add(asset)
    asset.media_kind = MediaKind.BRAND_PHOTO
    asset.path = result.primary_url
    asset.hash = result.hash
    asset.width = result.width
    asset.height = result.height
    asset.verified = True

    job.status = IngestStatus.DONE
    job.finished_at = utc_now()
    job.result = result.result_payload
    job.watermark_verified = False
    job.error_code = None
    job.error_message_ar = None
    staged_path = job.source_path
    job.source_path = None

    change_log.append(
        session,
        "media_ingested",
        actor_id=job.actor_id,
        payload={
            "job_id": job.id,
            "media_kind": job.media_kind.value,
            "site_asset_key": job.site_asset_key,
            "hash": result.hash,
            "bytes": result.byte_size or 0,
            # A site brand photo is not a published scan: the seal never
            # applies, but the stored image was reopened and verified.
            "watermark_applied": False,
            "watermark_verified": False,
            "verified": result.verified,
        },
    )
    session.commit()
    storage.remove_if_present(staged_path)


def _apply_failure(
    session: Session,
    job: IngestJob,
    error: errors.MediaError,
    *,
    book_id: int | None,
    edition_id: int | None,
) -> None:
    job.status = IngestStatus.FAILED
    job.finished_at = utc_now()
    job.error_code = error.code
    job.error_message_ar = error.message_ar
    job.watermark_verified = False
    job.result = None

    payload: dict[str, Any] = {
        "job_id": job.id,
        "media_kind": job.media_kind.value,
        "attempt": job.attempts,
        "error_code": error.code,
    }
    if job.author_id is not None:
        payload["author_id"] = job.author_id
    change_log.append(
        session,
        "media_ingest_failed",
        actor_id=job.actor_id,
        book_id=book_id,
        edition_id=edition_id,
        payload=payload,
    )
    if job.attempts >= job.max_attempts:
        # No retry remains: drop the staged source. Nothing was stored.
        staged_path = job.source_path
        job.source_path = None
        session.commit()
        storage.remove_if_present(staged_path)
    else:
        session.commit()


def _finalize(
    session: Session,
    job: IngestJob,
    result: pipeline.MediaResult,
    edition: Edition | None,
    *,
    book_id: int | None,
    edition_id: int | None,
) -> None:
    if edition is None:
        _apply_failure(
            session,
            job,
            errors.INTERNAL_ERROR,
            book_id=book_id,
            edition_id=edition_id,
        )
        return
    if not result.ok:
        _apply_failure(
            session,
            job,
            errors.from_code(result.error_code),
            book_id=edition.book_id,
            edition_id=edition.id,
        )
        return
    try:
        _apply_success(session, job, edition, result)
    except Exception:  # noqa: BLE001 - a DB failure must become an Arabic failure
        logger.exception("could not attach media for job %s", job.id)
        session.rollback()
        _apply_failure(
            session,
            job,
            errors.INTERNAL_ERROR,
            book_id=edition.book_id,
            edition_id=edition.id,
        )


def _finalize_author(
    session: Session,
    job: IngestJob,
    result: pipeline.MediaResult,
    author: Author | None,
) -> None:
    if author is None:
        _apply_failure(
            session,
            job,
            errors.INTERNAL_ERROR,
            book_id=None,
            edition_id=None,
        )
        return
    if not result.ok or not result.verified:
        _apply_failure(
            session,
            job,
            errors.from_code(result.error_code) if result.error_code else errors.INTERNAL_ERROR,
            book_id=None,
            edition_id=None,
        )
        return
    try:
        _apply_author_success(session, job, author, result)
    except Exception:  # noqa: BLE001 - a DB failure must become an Arabic failure
        logger.exception("could not attach author photo for job %s", job.id)
        session.rollback()
        _apply_failure(
            session,
            job,
            errors.INTERNAL_ERROR,
            book_id=None,
            edition_id=None,
        )


def _finalize_brand(
    session: Session,
    job: IngestJob,
    result: pipeline.MediaResult,
) -> None:
    if not result.ok or not result.verified:
        _apply_failure(
            session,
            job,
            errors.from_code(result.error_code) if result.error_code else errors.INTERNAL_ERROR,
            book_id=None,
            edition_id=None,
        )
        return
    try:
        _apply_brand_success(session, job, result)
    except Exception:  # noqa: BLE001 - a DB failure must become an Arabic failure
        logger.exception("could not attach brand photo for job %s", job.id)
        session.rollback()
        _apply_failure(
            session,
            job,
            errors.INTERNAL_ERROR,
            book_id=None,
            edition_id=None,
        )


def _worker_result(
    worker: Worker, spec: pipeline.MediaJobSpec
) -> pipeline.MediaResult:
    try:
        return worker(spec)
    except Exception:  # noqa: BLE001 - pool worker failures are data, not crashes
        logger.exception("media worker crashed for job %s", spec.job_id)
        return pipeline.MediaResult(
            ok=False,
            kind=spec.kind,
            error_code=errors.INTERNAL_ERROR.code,
            error_message_ar=errors.INTERNAL_ERROR.message_ar,
        )


def process_job(
    session: Session,
    job: IngestJob,
    *,
    worker: Worker = pipeline.process_media,
    settings: Settings | None = None,
) -> IngestJob:
    """Claim and process one pending job through the given worker."""
    config = _settings(settings)
    if not _claim(session, job):
        raise errors.JOB_NOT_RETRYABLE

    if job.media_kind is MediaKind.BRAND_PHOTO:
        result = _worker_result(worker, _brand_spec(job, config))
        _finalize_brand(session, job, result)
        return job

    if job.media_kind is MediaKind.AUTHOR_PHOTO:
        author = session.get(Author, job.author_id) if job.author_id else None
        if author is None:
            result = pipeline.MediaResult(
                ok=False,
                kind=job.media_kind,
                error_code=errors.INTERNAL_ERROR.code,
            )
            _finalize_author(session, job, result, None)
            return job
        result = _worker_result(worker, _author_spec(job, author, config))
        _finalize_author(session, job, result, author)
        return job

    edition = session.get(Edition, job.edition_id) if job.edition_id else None
    if edition is None:
        result = pipeline.MediaResult(
            ok=False,
            kind=job.media_kind,
            error_code=errors.INTERNAL_ERROR.code,
        )
        _finalize(session, job, result, None, book_id=None, edition_id=job.edition_id)
        return job

    spec = _spec(job, edition, config)
    result = _worker_result(worker, spec)
    _finalize(
        session,
        job,
        result,
        edition,
        book_id=edition.book_id,
        edition_id=edition.id,
    )
    return job


def run_pending_jobs(
    session: Session,
    *,
    limit: int = 5,
    worker: Worker = pipeline.process_media,
    settings: Settings | None = None,
    use_process_pool: bool = False,
) -> BatchOutcome:
    """Claim and process up to ``limit`` pending jobs, then persist results."""
    config = _settings(settings)
    pending = session.scalars(
        select(IngestJob)
        .where(IngestJob.status == IngestStatus.PENDING)
        .order_by(IngestJob.created_at, IngestJob.id)
        .limit(max(1, limit))
    ).all()

    claimed: list[tuple[IngestJob, Edition | None, Author | None]] = []
    for job in pending:
        if not _claim(session, job):
            continue
        if job.media_kind is MediaKind.BRAND_PHOTO:
            claimed.append((job, None, None))
        elif job.media_kind is MediaKind.AUTHOR_PHOTO:
            author = session.get(Author, job.author_id) if job.author_id else None
            claimed.append((job, None, author))
        else:
            edition = session.get(Edition, job.edition_id) if job.edition_id else None
            claimed.append((job, edition, None))

    if not claimed:
        return BatchOutcome(processed=0, done=0, failed=0)

    prepared: list[
        tuple[IngestJob, Edition | None, Author | None, pipeline.MediaResult]
    ] = []
    if use_process_pool:
        runnable: list[
            tuple[IngestJob, Edition | None, Author | None, pipeline.MediaJobSpec]
        ] = []
        for job, edition, author in claimed:
            if job.media_kind is MediaKind.BRAND_PHOTO:
                runnable.append((job, None, None, _brand_spec(job, config)))
            elif job.media_kind is MediaKind.AUTHOR_PHOTO:
                if author is None:
                    prepared.append((job, None, None, _missing_target_result(job)))
                else:
                    runnable.append(
                        (job, None, author, _author_spec(job, author, config))
                    )
            elif edition is None:
                prepared.append((job, None, None, _missing_target_result(job)))
            else:
                runnable.append((job, edition, None, _spec(job, edition, config)))
        if runnable:
            with ProcessPoolExecutor(max_workers=1) as pool:
                results = list(
                    pool.map(pipeline.process_media, [entry[3] for entry in runnable])
                )
            prepared.extend(
                (job, edition, author, result)
                for (job, edition, author, _spec_value), result in zip(
                    runnable, results, strict=True
                )
            )
    else:
        for job, edition, author in claimed:
            spec: pipeline.MediaJobSpec | None = None
            if job.media_kind is MediaKind.BRAND_PHOTO:
                spec = _brand_spec(job, config)
            elif job.media_kind is MediaKind.AUTHOR_PHOTO and author is not None:
                spec = _author_spec(job, author, config)
            elif job.media_kind is not MediaKind.AUTHOR_PHOTO and edition is not None:
                spec = _spec(job, edition, config)
            if spec is None:
                prepared.append(
                    (job, edition, author, _missing_target_result(job))
                )
                continue
            prepared.append(
                (job, edition, author, _worker_result(worker, spec))
            )

    done = failed = 0
    for job, edition, author, result in prepared:
        if job.media_kind is MediaKind.BRAND_PHOTO:
            _finalize_brand(session, job, result)
        elif job.media_kind is MediaKind.AUTHOR_PHOTO:
            _finalize_author(session, job, result, author)
        else:
            _finalize(
                session,
                job,
                result,
                edition,
                book_id=edition.book_id if edition else None,
                edition_id=edition.id if edition else job.edition_id,
            )
        if job.status is IngestStatus.DONE:
            done += 1
        else:
            failed += 1
    return BatchOutcome(processed=len(prepared), done=done, failed=failed)


def _missing_target_result(job: IngestJob) -> pipeline.MediaResult:
    return pipeline.MediaResult(
        ok=False,
        kind=job.media_kind,
        error_code=errors.INTERNAL_ERROR.code,
        error_message_ar=errors.INTERNAL_ERROR.message_ar,
    )


def ingest_media(
    session: Session,
    *,
    edition: Edition,
    media_kind: MediaKind | str,
    filename: str,
    data: bytes,
    actor_id: int | None = None,
    settings: Settings | None = None,
    worker: Worker = pipeline.process_media,
    max_attempts: int = 3,
) -> IngestJob:
    """Submit and run one job synchronously (tests, migration, CLI)."""
    job = submit_ingest_job(
        session,
        edition=edition,
        media_kind=media_kind,
        filename=filename,
        data=data,
        actor_id=actor_id,
        settings=settings,
        max_attempts=max_attempts,
        commit=True,
    )
    return process_job(session, job, worker=worker, settings=settings)


def ingest_author_photo(
    session: Session,
    *,
    author: Author,
    filename: str,
    data: bytes,
    actor_id: int | None = None,
    settings: Settings | None = None,
    max_attempts: int = 3,
    worker: Worker = pipeline.process_media,
) -> IngestJob:
    """Submit and run one author portrait synchronously (import, tests)."""
    job = submit_author_photo_job(
        session,
        author=author,
        filename=filename,
        data=data,
        actor_id=actor_id,
        settings=settings,
        max_attempts=max_attempts,
        commit=True,
    )
    return process_job(session, job, worker=worker, settings=settings)


def ingest_brand_photo(
    session: Session,
    *,
    asset_key: str,
    filename: str,
    data: bytes,
    actor_id: int | None = None,
    settings: Settings | None = None,
    max_attempts: int = 3,
    worker: Worker = pipeline.process_media,
) -> IngestJob:
    """Submit and run one site brand photo synchronously (import, tests)."""
    job = submit_brand_photo_job(
        session,
        asset_key=asset_key,
        filename=filename,
        data=data,
        actor_id=actor_id,
        settings=settings,
        max_attempts=max_attempts,
        commit=True,
    )
    return process_job(session, job, worker=worker, settings=settings)


def retry_job(
    session: Session,
    job: IngestJob,
    *,
    actor_id: int | None = None,
) -> IngestJob:
    """Return a failed job with attempts left to the queue."""
    if job.status is not IngestStatus.FAILED:
        raise errors.JOB_NOT_RETRYABLE
    if job.attempts >= job.max_attempts:
        raise errors.RETRY_EXHAUSTED
    if not job.source_path or not Path(job.source_path).is_file():
        raise errors.MISSING_SOURCE

    job.status = IngestStatus.PENDING
    job.error_code = None
    job.error_message_ar = None
    job.started_at = None
    job.finished_at = None
    session.flush()
    change_log.append(
        session,
        "media_ingest_retried",
        actor_id=actor_id or job.actor_id,
        book_id=None,
        edition_id=job.edition_id,
        payload={"job_id": job.id, "attempt": job.attempts},
    )
    return job


def recover_interrupted_jobs(session: Session) -> int:
    """Requeue ``processing`` rows left by a crash; fail those out of retries."""
    jobs = session.scalars(
        select(IngestJob).where(IngestJob.status == IngestStatus.PROCESSING)
    ).all()
    for job in jobs:
        if job.attempts >= job.max_attempts:
            _apply_failure(
                session, job, errors.INTERRUPTED, book_id=None, edition_id=job.edition_id
            )
            continue
        job.status = IngestStatus.PENDING
        job.started_at = None
        job.error_code = None
        job.error_message_ar = None
        change_log.append(
            session,
            "media_ingest_recovered",
            actor_id=job.actor_id,
            book_id=None,
            edition_id=job.edition_id,
            payload={"job_id": job.id, "attempt": job.attempts},
        )
    session.commit()
    return len(jobs)


def has_active_jobs(session: Session) -> bool:
    """True while any job is queued or processing.

    The builder reads this through ``/api/internal/rebuild-state`` and defers
    its CPU-heavy prerender until the watermarking pipeline is idle (the 2 GB
    droplet's memory budget). This module stays the only owner of job state;
    callers only ask the question.
    """
    active = session.scalar(
        select(IngestJob.id)
        .where(IngestJob.status.in_([IngestStatus.PENDING, IngestStatus.PROCESSING]))
        .limit(1)
    )
    return active is not None


def job_status(job: IngestJob) -> dict[str, Any]:
    """The admin's view of one job (Story 2.5 renders it)."""
    error = errors.from_code(job.error_code) if job.error_code else None
    return {
        "id": job.id,
        "edition_id": job.edition_id,
        "author_id": job.author_id,
        "media_kind": job.media_kind.value,
        "status": job.status.value,
        "attempts": job.attempts,
        "max_attempts": job.max_attempts,
        "can_retry": job.can_retry,
        "watermark_verified": job.watermark_verified,
        "error": error.envelope()["error"] if error else None,
        "result": job.result,
        "created_at": _iso(job.created_at),
        "finished_at": _iso(job.finished_at),
    }


def list_statuses(
    session: Session,
    *,
    edition_id: int | None = None,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Admin-ready job summaries, newest first (Story 2.5's jobs surface)."""
    statement = (
        select(IngestJob).order_by(IngestJob.id.desc()).limit(max(1, limit))
    )
    if edition_id is not None:
        statement = statement.where(IngestJob.edition_id == edition_id)
    return [job_status(job) for job in session.scalars(statement).all()]


def retry_job_by_id(
    session: Session,
    job_id: int,
    *,
    actor_id: int | None = None,
) -> dict[str, Any] | None:
    """Requeue one failed job; ``None`` means the id does not exist.

    The router cannot hold a job row (only this module owns ingest state), so
    this is the one door the admin's retry button uses.
    """
    job = session.get(IngestJob, job_id)
    if job is None:
        return None
    retry_job(session, job, actor_id=actor_id)
    return job_status(job)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def run_worker_batch(settings: Settings | None = None, *, limit: int = 3) -> BatchOutcome:
    """Open a session, process a small batch, and close. Used by the loop."""
    from app.db import session_scope_for

    config = _settings(settings)
    with session_scope_for(config) as session:
        return run_pending_jobs(
            session,
            limit=limit,
            settings=config,
            use_process_pool=config.media_process_pool,
        )


async def media_worker_loop(settings: Settings | None = None) -> None:
    """Background poller: media work never runs on the request path."""
    config = _settings(settings)
    while True:
        try:
            await asyncio.to_thread(run_worker_batch, config)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - the poller must survive one bad batch
            logger.exception("media worker batch failed")
        await asyncio.sleep(max(1, config.media_jobs_poll_seconds))


async def stop_worker_loop(task: asyncio.Task[None] | None) -> None:
    if task is None:
        return
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
