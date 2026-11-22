"""One gate for every change-log write.

The schema requires past-tense event names and flat payloads; this module is
where that grammar is enforced before a row is added. Keeping it in one place
means a future service cannot accidentally write ``camelCase`` keys or embed an
object graph in history.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.analytics import AnalyticsEvent
from app.models.change_log import ChangeLog
from app.models.enums import ActorKind

# Past tense for change_log: edition_published, stock_changed, user_created.
_EVENT_PATTERN = re.compile(r"^[a-z][a-z0-9_]*ed$")
# Analytics names describe the tracked gesture itself (contact_tap, qr_scan,
# campaign_landing) — snake_case, but not necessarily past tense.
_ANALYTICS_EVENT_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
_KEY_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")

# Flat JSON values only. Dates travel as ISO 8601 strings, money as integers.
_FLAT_TYPES = (str, int, float, bool, type(None))


def append(
    session: Session,
    event: str,
    *,
    actor_id: int | None = None,
    book_id: int | None = None,
    edition_id: int | None = None,
    payload: dict[str, Any] | None = None,
) -> ChangeLog:
    """Append one history row; the caller's transaction makes it atomic."""
    if not _EVENT_PATTERN.fullmatch(event):
        raise ValueError(
            f"change_log event {event!r} must be past tense snake_case (e.g. stock_changed)"
        )

    flat_payload = payload or {}
    for key, value in flat_payload.items():
        if not isinstance(key, str) or not _KEY_PATTERN.fullmatch(key):
            raise ValueError(f"change_log payload key {key!r} must be snake_case")
        if not isinstance(value, _FLAT_TYPES):
            raise ValueError(
                f"change_log payload for {key!r} must be a flat JSON scalar, "
                f"got {type(value).__name__}"
            )

    entry = ChangeLog(
        event=event,
        actor_id=actor_id,
        actor_kind=ActorKind.STAFF if actor_id is not None else ActorKind.SYSTEM,
        book_id=book_id,
        edition_id=edition_id,
        payload=flat_payload,
    )
    session.add(entry)
    return entry


def append_analytics(
    session: Session,
    event: str,
    *,
    path: str | None = None,
    payload: dict[str, Any] | None = None,
) -> None:
    """Append a product event (no PII, flat payload, same grammar)."""
    if not _ANALYTICS_EVENT_PATTERN.fullmatch(event):
        raise ValueError(f"analytics event {event!r} must be snake_case")

    flat_payload = payload or {}
    for key, value in flat_payload.items():
        if not isinstance(key, str) or not _KEY_PATTERN.fullmatch(key):
            raise ValueError(f"analytics payload key {key!r} must be snake_case")
        if not isinstance(value, _FLAT_TYPES):
            raise ValueError(f"analytics payload for {key!r} must be a flat scalar")

    session.add(AnalyticsEvent(event=event, path=path, payload=flat_payload))


def iso(value: date | datetime | None) -> str | None:
    """Serialize a date for a flat payload (payloads never carry objects)."""
    return value.isoformat() if value is not None else None
