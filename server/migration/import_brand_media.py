"""Migrate the legacy About page's books photo into the media pipeline (Story 1.17).

The legacy ``daralafak.com/about`` page carries one image, ``brand_on_books.jpg``.
It is site-owned rather than a cover or a portrait, so it enters the **one**
media pipeline as the ``brand_photo`` kind: content sniffing, metadata
stripping, resize, hash-versioned storage and a reopened verify. The seal is
skipped by kind (the watermark invariant is for book assets), and the stored
URL plus intrinsic size land on a ``site_assets`` row the builder reads.

The committed source is the authoritative legacy file (Lesson E); ``--source``
can point at another copy. Dry-run is the default and touches neither the
database nor the media volume::

    uv run --directory server python -m migration.import_brand_media
    uv run --directory server python -m migration.import_brand_media --apply
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.config import Settings
from app.models.enums import IngestStatus, MediaKind
from app.models.site import SiteAsset
from app.services.media import errors, validation
from app.services.media import jobs as media_jobs
from app.services.media.errors import MediaError
from sqlalchemy.orm import Session

DEFAULT_ASSET_KEY = "about-books"
DEFAULT_SOURCE = Path(__file__).resolve().parent / "assets" / "brand_on_books.jpg"


@dataclass
class BrandImportReport:
    source: str
    asset_key: str
    dry_run: bool
    source_bytes: int = 0
    sha256: str | None = None
    sniffed: str | None = None
    status: str = "planned"
    error_code: str | None = None
    error_message_ar: str | None = None
    asset: dict[str, Any] | None = None
    audit: dict[str, Any] | None = None
    notes: list[str] = field(default_factory=list)

    @property
    def failed(self) -> bool:
        return self.status == "failed"

    def as_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "assetKey": self.asset_key,
            "dryRun": self.dry_run,
            "sourceBytes": self.source_bytes,
            "sha256": self.sha256,
            "sniffed": self.sniffed,
            "status": self.status,
            "errorCode": self.error_code,
            "errorMessageAr": self.error_message_ar,
            "asset": self.asset,
            "audit": self.audit,
            "notes": self.notes,
        }


def _existing_asset(session: Session, asset_key: str) -> SiteAsset | None:
    return session.get(SiteAsset, asset_key)


def run_brand_import(
    session: Session,
    *,
    source: Path,
    asset_key: str = DEFAULT_ASSET_KEY,
    dry_run: bool = True,
    force: bool = False,
    settings: Settings | None = None,
    actor_id: int | None = None,
) -> BrandImportReport:
    """Validate one brand image and (unless dry-run) ingest it.

    Nothing is written before validation passes. A failed ingest leaves no
    ``site_assets`` row; the job row records the Arabic cause for the admin.
    """
    report = BrandImportReport(
        source=str(source),
        asset_key=asset_key,
        dry_run=dry_run,
    )

    try:
        data = source.read_bytes()
    except OSError as exc:
        report.status = "failed"
        report.error_code = "source_missing"
        report.error_message_ar = (
            "لم يتم العثور على صورة الدار. تأكّد من مسار الملف ثم أعد المحاولة."
        )
        report.notes.append(str(exc))
        return report

    report.source_bytes = len(data)
    report.sha256 = hashlib.sha256(data).hexdigest()

    try:
        report.sniffed = validation.validate_upload(MediaKind.BRAND_PHOTO, data)
    except MediaError as exc:
        report.status = "failed"
        report.error_code = exc.code
        report.error_message_ar = exc.message_ar
        return report

    existing = _existing_asset(session, asset_key)
    if existing is not None and existing.verified and not force:
        report.status = "already-present"
        report.asset = _asset_payload(existing)
        report.notes.append("pass --force to re-ingest a changed source")
        return report

    if dry_run:
        report.status = "planned"
        return report

    job = media_jobs.ingest_brand_photo(
        session,
        asset_key=asset_key,
        filename=source.name,
        data=data,
        actor_id=actor_id,
        settings=settings,
    )
    if job.status is not IngestStatus.DONE:
        report.status = "failed"
        report.error_code = job.error_code or errors.INTERNAL_ERROR.code
        report.error_message_ar = (
            job.error_message_ar or errors.INTERNAL_ERROR.message_ar
        )
        return report

    asset = _existing_asset(session, asset_key)
    if asset is None:
        report.status = "failed"
        report.error_code = errors.INTERNAL_ERROR.code
        report.error_message_ar = errors.INTERNAL_ERROR.message_ar
        return report

    report.status = "imported"
    report.asset = _asset_payload(asset)
    report.audit = {"exists": True, "verified": asset.verified}
    return report


def _asset_payload(asset: SiteAsset) -> dict[str, Any]:
    return {
        "key": asset.key,
        "url": asset.path,
        "hash": asset.hash,
        "width": asset.width,
        "height": asset.height,
        "verified": asset.verified,
        "mediaKind": asset.media_kind.value,
    }


def _write_report(report: BrandImportReport, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report.as_dict(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> None:  # pragma: no cover - thin CLI wrapper
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--key", default=DEFAULT_ASSET_KEY)
    parser.add_argument("--apply", action="store_true", help="write the asset")
    parser.add_argument(
        "--force",
        action="store_true",
        help="re-ingest even when a verified asset already exists",
    )
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    from app.db import session_scope

    with session_scope() as session:
        report = run_brand_import(
            session,
            source=args.source,
            asset_key=args.key,
            dry_run=not args.apply,
            force=args.force,
        )

    if args.report:
        _write_report(report, args.report)
    print(json.dumps(report.as_dict(), ensure_ascii=False, indent=2))
    if report.failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
