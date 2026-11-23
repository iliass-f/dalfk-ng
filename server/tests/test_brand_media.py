"""Story 1.17 — the About page's brand photo is a pipeline asset.

The legacy books photo is not a cover: it is a fixed brand asset, so it enters
the **one** media pipeline as the distinct ``brand_photo`` kind. Validation,
metadata stripping, resize and the hash-versioned store are shared with every
other asset; the seal watermark is skipped by kind (the watermark invariant is
for book assets), and the stored file is reopened and verified. The audit
checks existence/decodability, exactly as it does for a portrait, so the asset
keeps its pipeline provenance end to end.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from app.models.change_log import ChangeLog
from app.models.enums import IngestStatus, MediaKind
from app.models.ingest import IngestJob
from app.models.site import SiteAsset
from app.services.media import audit, errors, jobs, storage
from migration.import_brand_media import DEFAULT_SOURCE, run_brand_import
from PIL import Image
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from media_helpers import cover_image_bytes, media_settings, summary_pdf_bytes

ASSET_KEY = "about-books"


def test_brand_photo_flows_through_the_pipeline_without_the_seal(
    db_session: Session, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)

    job = jobs.ingest_brand_photo(
        db_session,
        asset_key=ASSET_KEY,
        filename="brand_on_books.jpg",
        data=cover_image_bytes(1200, 800),
        settings=settings,
    )

    assert job.status is IngestStatus.DONE
    assert job.media_kind is MediaKind.BRAND_PHOTO
    assert job.watermark_verified is False
    assert job.result is not None
    assert job.result["watermark_verified"] is False
    assert job.result["verified"] is True

    asset = db_session.get(SiteAsset, ASSET_KEY)
    assert asset is not None
    assert asset.media_kind is MediaKind.BRAND_PHOTO
    assert asset.verified is True
    assert asset.path.startswith("/media/brand/about-books.")
    assert asset.path.endswith(".webp")
    assert asset.width == 1024
    assert asset.height and asset.height > 0

    stored = settings.media_root / storage.url_to_relative(asset.path)
    assert stored.is_file()
    with Image.open(stored) as image:
        assert image.format == "WEBP"

    ingested = db_session.scalars(
        select(ChangeLog)
        .where(ChangeLog.event == "media_ingested")
        .order_by(ChangeLog.id)
    ).all()
    assert len(ingested) == 1
    assert ingested[0].payload["media_kind"] == "brand_photo"
    assert ingested[0].payload["site_asset_key"] == ASSET_KEY
    assert ingested[0].payload["watermark_applied"] is False
    assert ingested[0].payload["verified"] is True


def test_brand_photo_rejects_non_images_before_storing(
    db_session: Session, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)

    with pytest.raises(errors.MediaError) as exc_info:
        jobs.ingest_brand_photo(
            db_session,
            asset_key=ASSET_KEY,
            filename="summary.pdf",
            data=summary_pdf_bytes(),
            settings=settings,
        )

    assert exc_info.value.code == "unsupported_type"
    assert db_session.scalar(select(func.count()).select_from(IngestJob)) == 0
    assert db_session.get(SiteAsset, ASSET_KEY) is None


def test_brand_import_is_dry_run_first_and_idempotent(
    db_session: Session, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    source = tmp_path / "brand_on_books.jpg"
    payload = cover_image_bytes(1200, 800)
    source.write_bytes(payload)

    dry = run_brand_import(
        db_session,
        source=source,
        asset_key=ASSET_KEY,
        dry_run=True,
        settings=settings,
    )
    assert dry.status == "planned"
    assert dry.source_bytes == len(payload)
    assert dry.sha256 == hashlib.sha256(payload).hexdigest()
    assert dry.sniffed == "png"
    assert db_session.get(SiteAsset, ASSET_KEY) is None

    applied = run_brand_import(
        db_session,
        source=source,
        asset_key=ASSET_KEY,
        dry_run=False,
        settings=settings,
    )
    assert applied.status == "imported"
    assert applied.asset is not None
    assert applied.asset["url"].startswith("/media/brand/about-books.")
    assert applied.asset["verified"] is True
    assert db_session.get(SiteAsset, ASSET_KEY) is not None

    again = run_brand_import(
        db_session,
        source=source,
        asset_key=ASSET_KEY,
        dry_run=False,
        settings=settings,
    )
    assert again.status == "already-present"
    assert db_session.scalar(select(func.count()).select_from(IngestJob)) == 1


def test_brand_import_rejects_an_unsupported_source_without_writing(
    db_session: Session, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    source = tmp_path / "brand_on_books.pdf"
    source.write_bytes(summary_pdf_bytes())

    report = run_brand_import(
        db_session,
        source=source,
        asset_key=ASSET_KEY,
        dry_run=False,
        settings=settings,
    )

    assert report.status == "failed"
    assert report.error_code == "unsupported_type"
    assert report.error_message_ar
    assert db_session.get(SiteAsset, ASSET_KEY) is None


def test_audit_covers_the_brand_photo(
    db_session: Session, tmp_path: Path
) -> None:
    settings = media_settings(tmp_path)
    jobs.ingest_brand_photo(
        db_session,
        asset_key=ASSET_KEY,
        filename="brand_on_books.jpg",
        data=cover_image_bytes(1200, 800),
        settings=settings,
    )

    refs = audit.published_assets(db_session)
    brand = [ref for ref in refs if ref.kind is MediaKind.BRAND_PHOTO]
    assert len(brand) == 1
    assert brand[0].site_asset_key == ASSET_KEY
    assert audit.verify_asset(settings.media_root, brand[0]) is True

    stored = settings.media_root / storage.url_to_relative(brand[0].url)
    stored.unlink()
    assert audit.verify_asset(settings.media_root, brand[0]) is False


def test_the_committed_legacy_brand_photo_exists() -> None:
    """The migration ships the authoritative legacy image (Lesson E)."""
    assert DEFAULT_SOURCE.is_file()
    with Image.open(DEFAULT_SOURCE) as image:
        assert image.format == "JPEG"
        assert image.width > 0 and image.height > 0
