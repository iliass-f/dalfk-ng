"""Monthly random audit of published media (NFR-8, SC-5).

Ingest verifies every asset once. This job is the second, independent check the
epic names: on the monthly trigger it samples a random 5% of every published
cover and summary, re-detects the watermark in the stored file, and writes the
result to ``change_log`` for the admin status surface (Epics 2/4 consume it).
Each missing mark is its own history row; the summary row carries the counts.

The sample is injectable (``rng`` and ``sample_percent``) so acceptance tests
can run a deterministic 100% sweep without weakening the production default.
"""

from __future__ import annotations

import logging
import math
import random
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models.catalog import Edition
from app.models.enums import MediaKind
from app.services import change_log
from app.services.media import pdfs, storage, watermark

logger = logging.getLogger(__name__)

SAMPLE_PERCENT = 5

_ASSET_COLUMNS: tuple[tuple[MediaKind, str], ...] = (
    (MediaKind.COVER_FRONT, "cover_front_path"),
    (MediaKind.COVER_BACK, "cover_back_path"),
    (MediaKind.SUMMARY, "summary_path"),
)


@dataclass(frozen=True)
class AssetRef:
    edition_id: int
    book_id: int
    kind: MediaKind
    url: str


@dataclass(frozen=True)
class AuditReport:
    published_assets: int
    sample_percent: int
    sample_size: int
    checked: int
    passed: int
    missing: tuple[AssetRef, ...] = field(default_factory=tuple)

    @property
    def missing_count(self) -> int:
        return len(self.missing)


def published_assets(session: Session) -> list[AssetRef]:
    """Every asset URL attached to a published edition."""
    refs: list[AssetRef] = []
    editions = session.scalars(
        select(Edition)
        .where(Edition.is_published.is_(True))
        .order_by(Edition.id)
    ).all()
    for edition in editions:
        if edition.id is None:
            continue
        for kind, column in _ASSET_COLUMNS:
            url = getattr(edition, column)
            if url:
                refs.append(
                    AssetRef(
                        edition_id=edition.id,
                        book_id=edition.book_id,
                        kind=kind,
                        url=url,
                    )
                )
    return refs


def verify_asset(media_root: Path | str, ref: AssetRef) -> bool:
    """True when the stored file exists and its watermark is detectable."""
    try:
        path = storage.absolute_path(media_root, ref.url)
        if not path.is_file():
            return False
        if ref.kind is MediaKind.SUMMARY:
            return pdfs.pdf_watermark_present(path.read_bytes())
        with Image.open(path) as stored:
            return watermark.image_watermark_present(stored)
    except (OSError, ValueError):
        return False


def run_audit(
    session: Session,
    *,
    media_root: Path | str,
    sample_percent: int = SAMPLE_PERCENT,
    rng: random.Random | None = None,
    actor_id: int | None = None,
    commit: bool = True,
) -> AuditReport:
    """Sample published assets, verify the mark, and log the result."""
    if sample_percent < 0 or sample_percent > 100:
        raise ValueError("sample_percent must be between 0 and 100")

    generator = rng or random.Random()
    refs = published_assets(session)
    if not refs or sample_percent == 0:
        sample: list[AssetRef] = []
    else:
        size = min(len(refs), max(1, math.ceil(len(refs) * sample_percent / 100)))
        sample = generator.sample(refs, size)

    missing = tuple(ref for ref in sample if not verify_asset(media_root, ref))

    change_log.append(
        session,
        "media_audit_completed",
        actor_id=actor_id,
        payload={
            "published_assets": len(refs),
            "sample_percent": sample_percent,
            "sample_size": len(sample),
            "checked": len(sample),
            "missing": len(missing),
        },
    )
    for ref in missing:
        change_log.append(
            session,
            "media_check_failed",
            actor_id=actor_id,
            book_id=ref.book_id,
            edition_id=ref.edition_id,
            payload={
                "media_kind": ref.kind.value,
                "path": ref.url,
            },
        )

    if commit:
        session.commit()

    report = AuditReport(
        published_assets=len(refs),
        sample_percent=sample_percent,
        sample_size=len(sample),
        checked=len(sample),
        passed=len(sample) - len(missing),
        missing=missing,
    )
    logger.info(
        "media audit: %s/%s assets carry the watermark (%s%% sample, %s missing)",
        report.passed,
        report.checked,
        sample_percent,
        report.missing_count,
    )
    return report


def latest_audit(session: Session) -> dict[str, object] | None:
    """The most recent monthly result, shaped for the admin status surface."""
    from app.models.change_log import ChangeLog

    row = session.scalars(
        select(ChangeLog)
        .where(ChangeLog.event == "media_audit_completed")
        .order_by(ChangeLog.occurred_at.desc(), ChangeLog.id.desc())
        .limit(1)
    ).first()
    if row is None:
        return None
    return {
        "occurred_at": row.occurred_at.isoformat(),
        **{key: value for key, value in row.payload.items()},
    }


def run_monthly_audit_job(settings: Settings | None = None) -> AuditReport | None:
    """APScheduler entry point: own session, own failure boundary."""
    from app.db import session_scope_for

    config = settings or get_settings()
    try:
        with session_scope_for(config) as session:
            return run_audit(
                session,
                media_root=config.media_root,
                sample_percent=SAMPLE_PERCENT,
            )
    except Exception:  # noqa: BLE001 - a failed audit logs, never crashes the app
        logger.exception("monthly media audit failed")
        return None
