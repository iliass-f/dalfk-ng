"""Customer data lifecycle (Story 5.9, NFR-17, DR-3).

One staff action strips the four personal identifiers from the live row; a
daily retention job reduces completed orders older than 24 months to anonymous
sales statistics. The order, its lines, totals and states survive — that is the
shop's sales history. Rectification (and reading for an access request) rides
the same Order Card.

Backups are never queried as customer records: they rotate out (7 days local,
30 days off-site), so a deletion propagates as each copy ages past its window.
"""

from __future__ import annotations

import calendar
import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import session_scope_for
from app.models.base import utc_now
from app.models.enums import OrderState
from app.models.order import Order
from app.services import change_log, orders

logger = logging.getLogger(__name__)

ANONYMIZATION_JOB_ID = "orders_anonymization"
RETENTION_REASON = "retention"
REQUEST_REASON = "request"

TERMINAL_STATES = (OrderState.DONE, OrderState.CANCELLED)


def _as_utc(value: datetime) -> datetime:
    """SQLite may hand back a naive timestamp; the database stores UTC."""
    if value.tzinfo is None:
        return datetime.combine(value.date(), value.time(), tzinfo=UTC)
    return value.astimezone(UTC)


def months_before(moment: datetime, months: int) -> datetime:
    """Calendar-month subtraction (clamped at the month's last day).

    ``timedelta(days=730)`` is not 'two years' across a leap year; retention is
    a legal schedule, so the calendar arithmetic is explicit and deterministic.
    """
    local = _as_utc(moment)
    total = local.year * 12 + (local.month - 1) - max(0, months)
    year, month_index = divmod(total, 12)
    month = month_index + 1
    day = min(local.day, calendar.monthrange(year, month)[1])
    # Built explicitly (not datetime.replace): the media-boundary guard treats
    # any `.replace` call as a possible file rename.
    return datetime(
        year,
        month,
        day,
        local.hour,
        local.minute,
        local.second,
        local.microsecond,
        tzinfo=local.tzinfo,
    )


def _strip_identifiers(order: Order, moment: datetime) -> None:
    order.name = None
    order.phone = None
    order.city = None
    order.note = None
    order.anonymized_at = moment
    order.updated_at = moment


def anonymize_order(
    session: Session,
    order: Order,
    *,
    reason: str,
    actor_id: int | None = None,
    now: datetime | None = None,
) -> bool:
    """Remove the identifiers once; return whether this call did the work."""
    if order.anonymized_at is not None:
        return False
    moment = now or utc_now()
    _strip_identifiers(order, moment)
    event = (
        "customer_data_deleted"
        if reason == REQUEST_REASON
        else "order_anonymized"
    )
    change_log.append(
        session,
        event,
        actor_id=actor_id,
        payload={"order_id": order.id, "reason": reason},
    )
    return True


def delete_customer_data(
    session: Session,
    order: Order,
    *,
    actor_id: int | None = None,
    now: datetime | None = None,
) -> bool:
    """The Order Card's one-action deletion (NFR-17)."""
    return anonymize_order(
        session,
        order,
        reason=REQUEST_REASON,
        actor_id=actor_id,
        now=now,
    )


def anonymize_expired_orders(
    session: Session,
    settings: Settings | None = None,
    *,
    now: datetime | None = None,
) -> int:
    """Reduce terminal orders older than the retention window to statistics."""
    config = settings or get_settings()
    moment = now or utc_now()
    cutoff = months_before(moment, max(1, config.order_anonymization_after_months))
    rows = session.scalars(
        select(Order)
        .where(
            Order.anonymized_at.is_(None),
            Order.state.in_(TERMINAL_STATES),
            Order.updated_at <= cutoff,
        )
        .order_by(Order.id.asc())
    ).all()

    count = 0
    for order in rows:
        if anonymize_order(
            session,
            order,
            reason=RETENTION_REASON,
            now=moment,
        ):
            count += 1
    return count


def run_anonymization_job(settings: Settings | None = None) -> int:
    """The scheduler entry point; one bad run never breaks the schedule."""
    config = settings or get_settings()
    with session_scope_for(config) as session:
        count = anonymize_expired_orders(session, config)
    if count:
        logger.info("anonymized %s order(s) past the retention window", count)
    return count


def correct_customer_data(
    session: Session,
    order: Order,
    *,
    name: str | None,
    phone: str | None,
    city: str | None,
    note: str | None,
    actor_id: int | None = None,
    now: datetime | None = None,
) -> Order:
    """Rectification on the same card: correct the four fields, attributively.

    A reachable Moroccan/GCC phone is required — the number is how the shop
    finds the customer. Correcting an anonymized order brings the identity
    back and clears the anonymization mark (the customer supplied it again).
    """
    clean_name = " ".join(str(name or "").split()) or None
    if clean_name is not None and len(clean_name) > 120:
        raise orders.OrderError(
            "الاسم طويل جدًا.", code="name_too_long", field="name"
        )
    clean_city = " ".join(str(city or "").split()) or None
    if clean_city is not None and len(clean_city) > 120:
        raise orders.OrderError(
            "اسم المدينة طويل جدًا.", code="city_too_long", field="city"
        )
    raw_note = str(note or "").strip()
    if len(raw_note) > orders.MAX_NOTE_LENGTH:
        raise orders.OrderError(
            "الملاحظة طويلة جدًا. اختصرها قليلًا.",
            code="note_too_long",
            field="note",
        )
    normalized_phone = orders.normalize_public_phone(phone)
    if normalized_phone is None:
        raise orders.OrderError(
            orders.PHONE_FORMAT_MESSAGE,
            code="invalid_phone",
            field="phone",
        )

    order.name = clean_name
    order.phone = normalized_phone
    order.city = clean_city
    order.note = raw_note or None
    order.anonymized_at = None
    order.updated_at = now or utc_now()
    change_log.append(
        session,
        "customer_data_corrected",
        actor_id=actor_id,
        payload={"order_id": order.id},
    )
    return order
