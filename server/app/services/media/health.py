"""Read-only ingest-job health for the observability gauges (Story 4.2).

The runner owns every write to ``ingest_jobs``; this module only counts rows
and reads the oldest pending timestamp, so it stays outside the one-writer
path. A failed read is reported as an empty/None observation, never an app
error.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from sqlalchemy import func, select

from app.config import Settings
from app.db import session_scope_for
from app.models.base import utc_now
from app.models.enums import IngestStatus
from app.models.ingest import IngestJob

logger = logging.getLogger(__name__)


def collect_ingest_health(
    settings: Settings,
) -> list[tuple[int, dict[str, str]]]:
    """One observation per ingest status, including zeroes.

    Zeroes matter: a dashboard must show "0 failed" rather than "no data" when
    the queue is healthy.
    """
    counts = {status: 0 for status in IngestStatus}
    try:
        with session_scope_for(settings) as session:
            rows = session.execute(
                select(IngestJob.status, func.count(IngestJob.id)).group_by(
                    IngestJob.status
                )
            ).all()
        for status, count in rows:
            try:
                counts[IngestStatus(status)] = int(count)
            except ValueError:
                continue
    except Exception:  # noqa: BLE001 - telemetry must never break the app
        logger.warning("could not read ingest job counts", exc_info=True)
        return []
    return [(counts[status], {"status": status.value}) for status in IngestStatus]


def oldest_pending_job_age(settings: Settings) -> float | None:
    """Seconds since the oldest pending ingest job, or None when idle."""
    try:
        with session_scope_for(settings) as session:
            oldest = session.scalar(
                select(func.min(IngestJob.created_at)).where(
                    IngestJob.status == IngestStatus.PENDING
                )
            )
    except Exception:  # noqa: BLE001
        logger.warning("could not read the pending queue age", exc_info=True)
        return None
    if oldest is None:
        return None
    if oldest.tzinfo is None:
        oldest = datetime.combine(oldest.date(), oldest.time(), tzinfo=UTC)
    return max(0.0, (utc_now() - oldest).total_seconds())
