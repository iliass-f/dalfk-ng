"""The Order Ledger's business rules (Story 5.1).

One place owns order creation, normalization, duplicate detection and the
server-computed total. The admin quick-add row is only a form around these
functions; the future public checkout (Story 5.5) will call the same service
and let the server compute from fixed prices.

Money is integer centimes. No phone number, name or note ever enters
``change_log``: the audit row carries the order id, source, quantity and total.
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.config import Settings, get_settings
from app.models.base import utc_now
from app.models.catalog import Book, Edition
from app.models.enums import OrderSource, OrderState, StockState
from app.models.order import Order
from app.services import change_log, parrot

MAX_TITLE_LENGTH = 300
MAX_QUANTITY = 999
MAX_NOTE_LENGTH = 2000
DEFAULT_DUPLICATE_WINDOW_MINUTES = 10
STALE_AFTER_WORKING_MINUTES = 4 * 60
# Story 5.6 — the Order Card shows a returning customer's last few orders, by
# normalized phone alone (FR-23). More than five is a list, not a glance.
CUSTOMER_HISTORY_LIMIT = 5
_PHONE_RE = re.compile(r"^\d{6,20}$")
_STATE_TIMESTAMP = {
    OrderState.CONTACTED: "contacted_at",
    OrderState.PREPARED: "prepared_at",
    OrderState.DONE: "done_at",
    OrderState.CANCELLED: "cancelled_at",
}
_STATE_EVENT = {
    OrderState.NEW: "order_reopened",
    OrderState.CONTACTED: "order_contacted",
    OrderState.PREPARED: "order_prepared",
    OrderState.DONE: "order_completed",
    OrderState.CANCELLED: "order_cancelled",
}


class OrderError(Exception):
    """A plain-language refusal the quick-add row renders under its field."""

    def __init__(
        self, message_ar: str, *, code: str, field: str | None = None
    ) -> None:
        super().__init__(message_ar)
        self.message_ar = message_ar
        self.code = code
        self.field = field


class DuplicateOrderError(OrderError):
    """A same-phone order inside the window: prompt, never silently create."""

    def __init__(self, existing_order_id: int) -> None:
        super().__init__(
            "هل هذا الطلب موجود؟ سُجّل طلب لنفس الرقم قبل قليل.",
            code="duplicate_order",
            field="phone",
        )
        self.existing_order_id = existing_order_id


def normalize_phone(value: str | None) -> str:
    """Digits only: ``+212 612-345-678`` and ``212612345678`` are one phone."""
    digits = re.sub(r"\D", "", value or "")
    return digits


# Story 5.5's public checkout is stricter than the staff quick-add row: a web
# customer must leave a reachable Moroccan or GCC number (a wrong number is a
# lost order). Local Moroccan numbers and full international forms are both
# accepted; everything else is refused with a specific Arabic sentence.
PHONE_FORMAT_MESSAGE = (
    "أدخل رقمًا مغربيًا (06XXXXXXXX) أو خليجيًا مع رمز الدولة "
    "(مثل ‎+966 50 123 4567)."
)
MAX_PUBLIC_LINE_ITEMS = 100
_GCC_PHONE_BODIES = {
    "966": r"5\d{8}",  # Saudi Arabia
    "971": r"5\d{8}",  # United Arab Emirates
    "974": r"[3567]\d{7}",  # Qatar
    "965": r"[569]\d{7}",  # Kuwait
    "973": r"[367]\d{7}",  # Bahrain
    "968": r"[79]\d{7}",  # Oman
}


def normalize_public_phone(value: str | None) -> str | None:
    """Return the canonical digit form, or ``None`` for a foreign/invalid one."""
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("00"):
        digits = digits[2:]

    local = re.fullmatch(r"0([5-7]\d{8})", digits)
    if local:
        return f"212{local.group(1)}"
    international = re.fullmatch(r"212([5-7]\d{8})", digits)
    if international:
        return f"212{international.group(1)}"

    for code, body in _GCC_PHONE_BODIES.items():
        if digits.startswith(code) and re.fullmatch(body, digits[len(code) :]):
            return digits
    return None


def display_public_phone(normalized: str) -> str:
    """A readable Arabic-facing form: ``06 12 34 56 78`` / ``+966 50 123 4567``."""
    if normalized.startswith("212") and len(normalized) == 12:
        local = f"0{normalized[3:]}"
        return " ".join(
            (local[:2], local[2:4], local[4:6], local[6:8], local[8:10])
        )
    for code in _GCC_PHONE_BODIES:
        if not normalized.startswith(code):
            continue
        rest = normalized[len(code) :]
        if code in ("966", "971"):
            return f"+{code} {rest[:2]} {rest[2:5]} {rest[5:]}"
        return f"+{code} {rest[:4]} {rest[4:]}"
    return normalized


def checkout_promise(normalized: str) -> str:
    """The DR-4 confirmation: one sentence, no payment and no instant promise."""
    return (
        "طلبك أُرسل. سنتصل بك اليوم على الرقم "
        f"{display_public_phone(normalized)}."
    )



def shop_day_start(settings: Settings, *, now: datetime | None = None) -> datetime:
    """The shop's current day begins at local midnight, returned in UTC."""
    moment = now or utc_now()
    local = moment.astimezone(ZoneInfo(settings.shop_timezone))
    start = datetime.combine(local.date(), time.min, tzinfo=local.tzinfo)
    return start.astimezone(UTC)


def _as_utc(value: datetime) -> datetime:
    """SQLite may hand back a naive timestamp; the database stores UTC."""
    if value.tzinfo is None:
        return datetime.combine(value.date(), value.time(), tzinfo=UTC)
    return value.astimezone(UTC)


def _workdays(settings: Settings) -> set[int]:
    days: set[int] = set()
    for part in settings.shop_workdays.split(","):
        try:
            day = int(part.strip())
        except ValueError:
            continue
        if 0 <= day <= 6:
            days.add(day)
    return days or {0, 1, 2, 3, 4, 5}


def working_minutes_between(
    start: datetime, end: datetime, settings: Settings
) -> float:
    """Elapsed minutes inside the shop's configured hours and workdays.

    The 4-working-hour stale flag must not count nights or the closed day. All
    arithmetic is done on UTC-converted instants so a DST shift can never
    invent or erase an hour.
    """
    begin = _as_utc(start)
    finish = _as_utc(end)
    if finish <= begin:
        return 0.0

    zone = ZoneInfo(settings.shop_timezone)
    local_begin = begin.astimezone(zone)
    local_finish = finish.astimezone(zone)
    open_hour = max(0, min(23, int(settings.shop_open_hour)))
    close_hour = max(open_hour, min(24, int(settings.shop_close_hour)))
    workdays = _workdays(settings)

    total_minutes = 0.0
    day: date = local_begin.date()
    last_day = local_finish.date()
    while day <= last_day:
        if day.weekday() in workdays:
            day_open = datetime.combine(day, time(hour=open_hour), tzinfo=zone)
            if close_hour >= 24:
                day_close = datetime.combine(
                    day + timedelta(days=1), time.min, tzinfo=zone
                )
            else:
                day_close = datetime.combine(
                    day, time(hour=close_hour), tzinfo=zone
                )
            segment_start = max(day_open, local_begin)
            segment_end = min(day_close, local_finish)
            if segment_end > segment_start:
                total_minutes += (
                    segment_end.astimezone(UTC) - segment_start.astimezone(UTC)
                ).total_seconds() / 60
        day += timedelta(days=1)
    return total_minutes


def is_stale(
    order: Order, settings: Settings, *, now: datetime | None = None
) -> bool:
    """Only an order still in ``new`` can be stale, and only after four hours."""
    if OrderState(order.state) is not OrderState.NEW:
        return False
    if order.created_at is None:
        return False
    waited = working_minutes_between(order.created_at, now or utc_now(), settings)
    return waited > STALE_AFTER_WORKING_MINUTES


def transition_order(
    session: Session,
    order: Order,
    target: str | OrderState,
    *,
    reason: str | None = None,
    actor_id: int | None = None,
    now: datetime | None = None,
) -> Order:
    """One tap moves the order; the timestamp and history row are in the same commit.

    Tapping the current state is a no-op. Cancellation is distinct from done and
    requires a reason; a mis-tap is corrected by tapping the next state, which
    leaves the earlier timestamp as history rather than pretending it never
    happened.
    """
    try:
        state = OrderState(str(target))
    except ValueError as exc:
        raise OrderError(
            "حالة الطلب غير معروفة. اختر حالة من القائمة.",
            code="invalid_state",
            field="state",
        ) from exc

    current = OrderState(order.state)
    if state is current:
        return order

    clean_reason = _clean(reason, limit=500)
    if state is OrderState.CANCELLED and not clean_reason:
        raise OrderError(
            "اذكر سبب الإلغاء قبل حفظه.",
            code="reason_required",
            field="reason",
        )

    moment = now or utc_now()
    order.state = state
    order.updated_at = moment
    timestamp_field = _STATE_TIMESTAMP.get(state)
    if timestamp_field is not None:
        setattr(order, timestamp_field, moment)
    if state is OrderState.CANCELLED:
        order.cancel_reason = clean_reason

    payload: dict[str, Any] = {
        "order_id": order.id,
        "from_state": current.value,
        "to_state": state.value,
    }
    if state is OrderState.CANCELLED:
        payload["reason"] = clean_reason
    change_log.append(
        session,
        _STATE_EVENT[state],
        actor_id=actor_id,
        payload=payload,
    )
    return order


def _clean(value: str | None, *, limit: int) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.split()).strip()
    return cleaned[:limit] or None


def _validated(
    *,
    title: str,
    quantity: int,
    unit_price_centimes: int,
    phone: str,
    source: str | OrderSource,
    city: str | None,
    note: str | None,
    name: str | None,
) -> dict[str, Any]:
    clean_title = " ".join((title or "").split()).strip()
    if not clean_title:
        raise OrderError("أدخل عنوان الكتاب.", code="title_required", field="title")
    if len(clean_title) > MAX_TITLE_LENGTH:
        raise OrderError(
            "عنوان الكتاب طويل جدًا.",
            code="title_too_long",
            field="title",
        )
    try:
        count = int(quantity)
    except (TypeError, ValueError):
        count = 0
    if isinstance(quantity, bool) or count < 1 or count > MAX_QUANTITY:
        raise OrderError(
            "أدخل كمية صحيحة بين 1 و999.",
            code="invalid_quantity",
            field="quantity",
        )
    if isinstance(unit_price_centimes, bool) or not isinstance(
        unit_price_centimes, int
    ):
        raise OrderError(
            "أدخل السعر بالدرهم كعدد صحيح.",
            code="invalid_price",
            field="unit_price_centimes",
        )
    if unit_price_centimes < 0:
        raise OrderError(
            "لا يمكن أن يكون السعر سالبًا.",
            code="invalid_price",
            field="unit_price_centimes",
        )
    normalized = normalize_phone(phone)
    if not _PHONE_RE.fullmatch(normalized):
        raise OrderError(
            "أدخل رقم هاتف صحيحًا (6 إلى 20 رقمًا).",
            code="invalid_phone",
            field="phone",
        )
    try:
        source_value = OrderSource(str(source))
    except ValueError as exc:
        raise OrderError(
            "اختر مصدر الطلب: ويب أو واتساب أو هاتف.",
            code="invalid_source",
            field="source",
        ) from exc

    return {
        "title": clean_title,
        "quantity": count,
        "unit_price_centimes": unit_price_centimes,
        "phone": normalized,
        "source": source_value,
        "city": _clean(city, limit=120),
        "note": _clean(note, limit=MAX_NOTE_LENGTH),
        "name": _clean(name, limit=120),
    }


def duplicate_order(
    session: Session,
    phone: str,
    *,
    within_minutes: int = DEFAULT_DUPLICATE_WINDOW_MINUTES,
    now: datetime | None = None,
) -> Order | None:
    """The most recent order for this phone inside the duplicate window."""
    moment = now or utc_now()
    cutoff = moment - timedelta(minutes=max(0, within_minutes))
    return session.scalars(
        select(Order)
        .where(Order.phone == normalize_phone(phone), Order.created_at >= cutoff)
        .order_by(Order.created_at.desc(), Order.id.desc())
        .limit(1)
    ).first()


def create_order(
    session: Session,
    *,
    title: str,
    quantity: int,
    unit_price_centimes: int,
    phone: str,
    source: str | OrderSource = OrderSource.PHONE,
    city: str | None = None,
    note: str | None = None,
    name: str | None = None,
    book_id: int | None = None,
    actor_id: int | None = None,
    confirm_duplicate: bool = False,
    duplicate_window_minutes: int = DEFAULT_DUPLICATE_WINDOW_MINUTES,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> Order:
    """Create one order, computing the total from the submitted line.

    Free text is valid; when ``book_id`` names an existing work it is stored on
    the line item so a later story can link the order to the catalog. The
    caller has already been warned about a same-phone order unless
    ``confirm_duplicate`` is true.

    The parrot fires here — in the same transaction — for every source, so the
    quick-add row and the future public checkout can never forget it (Story
    5.3). Notification state lives in ``jobs``; the ledger schema is untouched.
    """
    config = settings or get_settings()
    values = _validated(
        title=title,
        quantity=quantity,
        unit_price_centimes=unit_price_centimes,
        phone=phone,
        source=source,
        city=city,
        note=note,
        name=name,
    )
    if book_id is not None and session.get(Book, book_id) is None:
        raise OrderError(
            "الكتاب المختار غير موجود. اكتب العنوان يدويًا.",
            code="book_not_found",
            field="title",
        )

    existing = duplicate_order(
        session,
        values["phone"],
        within_minutes=duplicate_window_minutes,
        now=now,
    )
    if existing is not None and not confirm_duplicate:
        raise DuplicateOrderError(int(existing.id))

    line_total = values["quantity"] * values["unit_price_centimes"]
    moment = now or utc_now()
    order = Order(
        name=values["name"],
        phone=values["phone"],
        city=values["city"],
        note=values["note"],
        line_items=[
            {
                "title": values["title"],
                "book_id": book_id,
                "quantity": values["quantity"],
                "unit_price_centimes": values["unit_price_centimes"],
                "line_total_centimes": line_total,
            }
        ],
        source=values["source"],
        state=OrderState.NEW,
        total_centimes=line_total,
        created_at=moment,
        updated_at=moment,
    )
    session.add(order)
    session.flush()
    change_log.append(
        session,
        "order_created",
        actor_id=actor_id,
        payload={
            "order_id": order.id,
            "source": values["source"].value,
            "quantity": values["quantity"],
            "total_centimes": line_total,
        },
    )
    parrot.queue_order_alert(session, order, config)
    return order


def _public_line_values(line: Any) -> tuple[str, int]:
    """One submitted cart line → ``(slug, quantity)`` with Arabic field copy."""
    if not isinstance(line, dict):
        raise OrderError(
            "كتاب غير معروف في سلّتك. أعد تحميل الصفحة.",
            code="invalid_item",
            field="items",
        )
    slug = str(line.get("slug") or "").strip()
    if not slug:
        raise OrderError(
            "كتاب غير معروف في سلّتك. أعد تحميل الصفحة.",
            code="invalid_item",
            field="items",
        )
    raw_quantity = line.get("quantity", 1)
    if isinstance(raw_quantity, bool):
        raw_quantity = None
    try:
        quantity = int(raw_quantity)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        quantity = 0
    if quantity < 1 or quantity > MAX_QUANTITY:
        raise OrderError(
            "أدخل كمية صحيحة بين 1 و999.",
            code="invalid_quantity",
            field="items",
        )
    return slug, quantity


def create_web_order(
    session: Session,
    *,
    name: str | None,
    phone: str | None,
    city: str | None,
    note: str | None,
    lines: list[dict[str, Any]],
    actor_id: int | None = None,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> Order:
    """Create a public web order; the catalog is the only price authority.

    Every slug must resolve to a published, orderable edition, and each line's
    unit price is read from that edition at request time — the client's cart
    total is guidance, never trusted (FR-18). Customer fields keep the form's
    values on error by refusing rather than truncating.
    """
    config = settings or get_settings()

    raw_name = " ".join(str(name or "").split())
    if not raw_name:
        raise OrderError("أدخل الاسم الكامل.", code="name_required", field="name")
    if len(raw_name) > 120:
        raise OrderError("الاسم طويل جدًا.", code="name_too_long", field="name")

    raw_city = " ".join(str(city or "").split())
    if not raw_city:
        raise OrderError("أدخل المدينة.", code="city_required", field="city")
    if len(raw_city) > 120:
        raise OrderError("اسم المدينة طويل جدًا.", code="city_too_long", field="city")

    raw_note = str(note or "").strip()
    if len(raw_note) > MAX_NOTE_LENGTH:
        raise OrderError(
            "الملاحظة طويلة جدًا. اختصرها قليلًا.",
            code="note_too_long",
            field="note",
        )

    normalized_phone = normalize_public_phone(phone)
    if normalized_phone is None:
        raise OrderError(
            PHONE_FORMAT_MESSAGE, code="invalid_phone", field="phone"
        )

    if not lines:
        raise OrderError(
            "سلّتك فارغة. أضف كتابًا قبل إرسال الطلب.",
            code="empty_cart",
            field="items",
        )
    if len(lines) > MAX_PUBLIC_LINE_ITEMS:
        raise OrderError(
            "عدد الكتب في الطلب كبير جدًا. أتمم طلبك على دفعتين.",
            code="too_many_items",
            field="items",
        )

    merged: dict[str, int] = {}
    for raw_line in lines:
        slug, quantity = _public_line_values(raw_line)
        merged[slug] = min(MAX_QUANTITY, merged.get(slug, 0) + quantity)

    line_items: list[dict[str, Any]] = []
    total_centimes = 0
    total_quantity = 0
    for slug, quantity in merged.items():
        edition = session.scalar(
            select(Edition)
            .where(Edition.slug == slug, Edition.is_published.is_(True))
            .options(joinedload(Edition.book))
        )
        if edition is None or StockState(edition.stock_state) not in (
            StockState.AVAILABLE,
            StockState.ON_ORDER,
        ):
            raise OrderError(
                "بعض الكتب لم تعد متاحة. حدّث سلّتك ثم أعد المحاولة.",
                code="book_unavailable",
                field="items",
            )
        line_total = quantity * edition.price_centimes
        total_centimes += line_total
        total_quantity += quantity
        line_items.append(
            {
                "title": edition.book.title_ar,
                "book_id": edition.book_id,
                "quantity": quantity,
                "unit_price_centimes": edition.price_centimes,
                "line_total_centimes": line_total,
            }
        )

    moment = now or utc_now()
    order = Order(
        name=raw_name,
        phone=normalized_phone,
        city=raw_city,
        note=_clean(raw_note, limit=MAX_NOTE_LENGTH),
        line_items=line_items,
        source=OrderSource.WEB,
        state=OrderState.NEW,
        total_centimes=total_centimes,
        created_at=moment,
        updated_at=moment,
    )
    session.add(order)
    session.flush()
    change_log.append(
        session,
        "order_created",
        actor_id=actor_id,
        payload={
            "order_id": order.id,
            "source": OrderSource.WEB.value,
            "quantity": total_quantity,
            "total_centimes": total_centimes,
        },
    )
    parrot.queue_order_alert(session, order, config)
    return order


def web_order_response(order: Order) -> dict[str, Any]:
    """The confirmation payload: the promise is one complete Arabic sentence."""
    phone = order.phone or ""
    return {
        "orderId": order.id,
        "phone": phone,
        "displayPhone": display_public_phone(phone),
        "totalCentimes": order.total_centimes,
        "message": checkout_promise(phone),
    }


def list_orders(
    session: Session, *, since: datetime | None = None, limit: int = 200
) -> list[Order]:
    """Ledger rows newest first, optionally bounded to a day."""
    query = select(Order).order_by(Order.created_at.desc(), Order.id.desc())
    if since is not None:
        query = query.where(Order.created_at >= since)
    return list(session.scalars(query.limit(max(1, min(limit, 500)))).all())


def _line_payload(line: dict[str, Any]) -> dict[str, Any]:
    return {
        "title": line.get("title"),
        "bookId": line.get("book_id"),
        "quantity": line.get("quantity"),
        "unitPriceCentimes": line.get("unit_price_centimes"),
        "lineTotalCentimes": line.get("line_total_centimes"),
    }


def order_payload(
    order: Order,
    *,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """One ledger row for the SPA; machine enum values never reach the screen."""
    items = [_line_payload(line) for line in (order.line_items or [])]
    return {
        "id": order.id,
        "title": items[0]["title"] if items else "",
        "name": order.name,
        "phone": order.phone,
        "city": order.city,
        "note": order.note,
        "source": OrderSource(order.source).value,
        "state": OrderState(order.state).value,
        "totalCentimes": order.total_centimes,
        "lineItems": items,
        "createdAt": order.created_at.isoformat() if order.created_at else None,
        "updatedAt": order.updated_at.isoformat() if order.updated_at else None,
        "contactedAt": order.contacted_at.isoformat() if order.contacted_at else None,
        "preparedAt": order.prepared_at.isoformat() if order.prepared_at else None,
        "doneAt": order.done_at.isoformat() if order.done_at else None,
        "cancelledAt": order.cancelled_at.isoformat() if order.cancelled_at else None,
        "cancelReason": order.cancel_reason,
        "anonymizedAt": (
            order.anonymized_at.isoformat() if order.anonymized_at else None
        ),
        "isStale": bool(settings and is_stale(order, settings, now=now)),
    }


def order_payload_list(
    orders: list[Order],
    *,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    items = [
        order_payload(order, settings=settings, now=now) for order in orders
    ]
    # Stale orders are the ones nobody has touched; they lead the list without
    # breaking the newest-first order inside each group.
    if settings is not None:
        items.sort(key=lambda item: item["createdAt"] or "", reverse=True)
        items.sort(key=lambda item: item["isStale"], reverse=True)
    return {"items": items, "empty": not items}


def _customer_history_entry(
    *,
    order_id: int,
    line_items: list[dict[str, Any]] | None,
    source: str,
    state: str,
    total_centimes: int,
    created_at: datetime | None,
) -> dict[str, Any]:
    """One prior order, as much detail as the card needs and no more."""
    first = (line_items or [{}])[0]
    return {
        "id": order_id,
        "title": first.get("title") or "",
        "source": OrderSource(source).value,
        "state": OrderState(state).value,
        "totalCentimes": total_centimes,
        "createdAt": created_at.isoformat() if created_at else None,
    }


def _customer_history_maps(
    session: Session,
    phones: set[str],
    *,
    limit: int = CUSTOMER_HISTORY_LIMIT,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, int]]:
    """Per-number history and lifetime count, in two bounded queries.

    Recognition is by the normalized phone alone (FR-23). The window function
    returns only the newest rows per number, so a loyal customer's decade of
    orders never rides a request.
    """
    known = {phone for phone in phones if phone}
    if not known:
        return {}, {}

    counts = {
        str(phone): int(count)
        for phone, count in session.execute(
            select(Order.phone, func.count(Order.id))
            .where(Order.phone.in_(known))
            .group_by(Order.phone)
        ).all()
        if phone is not None
    }

    ranked = (
        select(
            Order.id.label("order_id"),
            Order.phone.label("phone"),
            Order.source.label("source"),
            Order.state.label("state"),
            Order.total_centimes.label("total_centimes"),
            Order.created_at.label("created_at"),
            Order.line_items.label("line_items"),
            func.row_number()
            .over(
                partition_by=Order.phone,
                order_by=(Order.created_at.desc(), Order.id.desc()),
            )
            .label("rank"),
        )
        .where(Order.phone.in_(known))
        .subquery()
    )
    # One extra row plus a toast of headroom for same-day duplicates, so every
    # card in today's ledger can exclude itself and still fill its history.
    rows = session.execute(
        select(ranked)
        .where(ranked.c.rank <= limit + 10)
        .order_by(ranked.c.phone, ranked.c.rank)
    ).all()

    histories: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        if not row.phone:
            continue
        histories.setdefault(str(row.phone), []).append(
            _customer_history_entry(
                order_id=row.order_id,
                line_items=row.line_items,
                source=row.source,
                state=row.state,
                total_centimes=row.total_centimes,
                created_at=row.created_at,
            )
        )
    return histories, counts


def ledger_payload(
    session: Session,
    orders_rows: list[Order],
    *,
    settings: Settings | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The day's ledger with each card's returning-customer history attached."""
    payload = order_payload_list(orders_rows, settings=settings, now=now)
    histories, counts = _customer_history_maps(
        session, {order.phone for order in orders_rows if order.phone}
    )
    for item in payload["items"]:
        phone = item["phone"]
        item["customerHistory"] = [
            entry
            for entry in histories.get(phone, [])
            if entry["id"] != item["id"]
        ][:CUSTOMER_HISTORY_LIMIT]
        item["customerOrderCount"] = counts.get(phone, 0)
    return payload


def _edition_for(book: Book) -> Edition | None:
    if not book.editions:
        return None
    return max(
        book.editions,
        key=lambda edition: (edition.is_current, edition.edition_number),
    )


def book_options(
    session: Session, query: str, *, limit: int = 6
) -> list[dict[str, Any]]:
    """Search-as-you-type over existing works, with the current price hint."""
    term = " ".join((query or "").split()).strip()[:120]
    if not term:
        return []
    books = session.scalars(
        select(Book)
        .where(
            or_(
                Book.title_ar.contains(term, autoescape=True),
                Book.title_fr.contains(term, autoescape=True),
            )
        )
        .order_by(Book.title_ar.asc(), Book.id.asc())
        .limit(max(1, min(limit, 12)))
        .options(selectinload(Book.editions))
    ).all()
    options: list[dict[str, Any]] = []
    for book in books:
        edition = _edition_for(book)
        options.append(
            {
                "id": book.id,
                "titleAr": book.title_ar,
                "titleFr": book.title_fr,
                "priceCentimes": edition.price_centimes if edition else None,
            }
        )
    return options
