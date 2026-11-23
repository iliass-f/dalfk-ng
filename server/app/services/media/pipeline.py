"""The pipeline entry point shared by the job runner and the migration (Story 3.2).

``process_media`` is CPU-bound and worker-safe: it takes a plain spec, touches
no database session, and returns a plain result. That is the one-writer
discipline — pool workers never write ``ingest_jobs.status``; only the runner
does. It does write the stored asset itself, because the media volume has
exactly one writer: this package.

Failures come back as data (Arabic code + cause + next step), never as a stack
trace, so the runner can persist a message the admin can show verbatim.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.models.enums import MediaKind
from app.services.media import errors, images, pdfs, validation

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MediaJobSpec:
    job_id: int
    kind: MediaKind
    source_path: str
    media_root: str
    edition_id: int | None = None
    book_id: int | None = None
    author_id: int | None = None
    site_asset_key: str | None = None
    ghostscript_binary: str = "gs"


@dataclass(frozen=True)
class MediaResult:
    ok: bool
    kind: MediaKind
    hash: str | None = None
    primary_relative_path: str | None = None
    primary_url: str | None = None
    byte_size: int | None = None
    width: int | None = None
    height: int | None = None
    page_count: int | None = None
    variants: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    watermark_verified: bool = False
    # The stored artifact was reopened and checked. For covers/summaries this
    # equals the watermark check; for an author portrait it means the image
    # decodes at the expected size (no watermark applies).
    verified: bool = False
    ghostscript_applied: bool = False
    ghostscript_note: str | None = None
    error_code: str | None = None
    error_message_ar: str | None = None

    @property
    def result_payload(self) -> dict[str, Any]:
        """The JSON stored on ``ingest_jobs.result`` (internal, may nest)."""
        return {
            "hash": self.hash,
            "primary_relative_path": self.primary_relative_path,
            "primary_url": self.primary_url,
            "byte_size": self.byte_size,
            "width": self.width,
            "height": self.height,
            "page_count": self.page_count,
            "variants": [dict(variant) for variant in self.variants],
            "watermark_verified": self.watermark_verified,
            "verified": self.verified,
            "ghostscript_applied": self.ghostscript_applied,
            "ghostscript_note": self.ghostscript_note,
        }


def _failure(error: errors.MediaError, kind: MediaKind) -> MediaResult:
    return MediaResult(
        ok=False,
        kind=kind,
        error_code=error.code,
        error_message_ar=error.message_ar,
    )


def process_media(spec: MediaJobSpec) -> MediaResult:
    """Validate, watermark, store and verify one asset. Never raises MediaError."""
    source = Path(spec.source_path)
    if not source.is_file():
        return _failure(errors.MISSING_SOURCE, spec.kind)

    try:
        data = source.read_bytes()
        validation.validate_upload(spec.kind, data)

        if spec.kind is MediaKind.SUMMARY:
            if spec.book_id is None:
                return _failure(errors.INTERNAL_ERROR, spec.kind)
            result = pdfs.process_pdf(
                data,
                book_id=spec.book_id,
                media_root=spec.media_root,
                ghostscript_binary=spec.ghostscript_binary,
            )
            return MediaResult(
                ok=True,
                kind=spec.kind,
                hash=result.hash,
                primary_relative_path=result.primary_relative_path,
                primary_url=result.primary_url,
                byte_size=result.bytes,
                page_count=result.page_count,
                watermark_verified=result.watermark_verified,
                verified=result.watermark_verified,
                ghostscript_applied=result.ghostscript_applied,
                ghostscript_note=result.ghostscript_note,
            )

        if spec.kind is MediaKind.BRAND_PHOTO:
            if spec.site_asset_key is None:
                return _failure(errors.INTERNAL_ERROR, spec.kind)
            image_result = images.process_image(
                data,
                asset_key=spec.site_asset_key,
                kind=spec.kind,
                media_root=spec.media_root,
            )
            variants = tuple(
                {
                    "width": variant.width,
                    "format": variant.format,
                    "relative_path": variant.relative_path,
                    "url": variant.url,
                    "bytes": variant.bytes,
                }
                for variant in image_result.variants
            )
            return MediaResult(
                ok=True,
                kind=spec.kind,
                hash=image_result.hash,
                primary_relative_path=image_result.primary_relative_path,
                primary_url=image_result.primary_url,
                byte_size=image_result.bytes,
                width=image_result.width,
                height=image_result.height,
                variants=variants,
                watermark_verified=False,
                verified=image_result.verified,
            )

        if spec.kind is MediaKind.AUTHOR_PHOTO:
            image_result = images.process_image(
                data,
                author_id=spec.author_id,
                kind=spec.kind,
                media_root=spec.media_root,
            )
            variants = tuple(
                {
                    "width": variant.width,
                    "format": variant.format,
                    "relative_path": variant.relative_path,
                    "url": variant.url,
                    "bytes": variant.bytes,
                }
                for variant in image_result.variants
            )
            return MediaResult(
                ok=True,
                kind=spec.kind,
                hash=image_result.hash,
                primary_relative_path=image_result.primary_relative_path,
                primary_url=image_result.primary_url,
                byte_size=image_result.bytes,
                width=image_result.width,
                height=image_result.height,
                variants=variants,
                watermark_verified=False,
                verified=image_result.verified,
            )

        if spec.book_id is None:
            return _failure(errors.INTERNAL_ERROR, spec.kind)
        image_result = images.process_image(
            data,
            book_id=spec.book_id,
            kind=spec.kind,
            media_root=spec.media_root,
        )
        variants = tuple(
            {
                "width": variant.width,
                "format": variant.format,
                "relative_path": variant.relative_path,
                "url": variant.url,
                "bytes": variant.bytes,
            }
            for variant in image_result.variants
        )
        return MediaResult(
            ok=True,
            kind=spec.kind,
            hash=image_result.hash,
            primary_relative_path=image_result.primary_relative_path,
            primary_url=image_result.primary_url,
            byte_size=image_result.bytes,
            width=image_result.width,
            height=image_result.height,
            variants=variants,
            watermark_verified=image_result.watermark_verified,
            verified=image_result.verified,
        )
    except errors.MediaError as exc:
        return _failure(exc, spec.kind)
    except Exception:  # noqa: BLE001 - the boundary must never leak a stack
        logger.exception("media ingest failed unexpectedly for job %s", spec.job_id)
        return _failure(errors.INTERNAL_ERROR, spec.kind)
