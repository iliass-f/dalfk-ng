"""The admin stats surface's read model (Story 4.2).

Reads the shop's own append-only tables — ``analytics_events`` for product
usage, ``change_log`` for catalog activity — server-side. No third-party
tracker, no payload/PII ever leaves the service: only event names, counts and
the last occurrence. Later epics' events appear here with no schema change.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.analytics import AnalyticsEvent
from app.models.base import utc_now
from app.models.change_log import ChangeLog

MAX_EVENT_KINDS = 20


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = datetime.combine(value.date(), value.time(), tzinfo=UTC)
    return value.isoformat()


def _event_rows(session: Session, model: Any) -> list[dict[str, Any]]:
    rows = session.execute(
        select(
            model.event,
            func.count(model.id),
            func.max(model.occurred_at),
        )
        .group_by(model.event)
        .order_by(func.count(model.id).desc(), model.event.asc())
        .limit(MAX_EVENT_KINDS)
    ).all()
    return [
        {
            "event": event,
            "count": int(count),
            "lastAt": _iso(last_at),
        }
        for event, count, last_at in rows
    ]


def _total(session: Session, model: Any) -> int:
    return int(session.scalar(select(func.count(model.id))) or 0)


def overview(session: Session) -> dict[str, Any]:
    """Counts by event, newest activity included; payloads never returned."""
    return {
        "generatedAt": _iso(utc_now()),
        "analytics": {
            "total": _total(session, AnalyticsEvent),
            "events": _event_rows(session, AnalyticsEvent),
        },
        "catalog": {
            "total": _total(session, ChangeLog),
            "events": _event_rows(session, ChangeLog),
        },
    }
