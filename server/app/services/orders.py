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
from datetime import UTC, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.config import Settings
from app.models.base import utc_now
from app.models.catalog import Book, Edition
from app.models.enums import OrderSource, OrderState
from app.models.order import Order
from app.services import change_log

MAX_TITLE_LENGTH = 300
MAX_QUANTITY = 999
MAX_NOTE_LENGTH = 2000
DEFAULT_DUPLICATE_WINDOW_MINUTES = 10
_PHONE_RE = re.compile(r"^\d{6,20}$")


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


def shop_day_start(settings: Settings, *, now: datetime | None = None) -> datetime:
    """The shop's current day begins at local midnight, returned in UTC."""
    moment = now or utc_now()
    local = moment.astimezone(ZoneInfo(settings.shop_timezone))
    start = datetime.combine(local.date(), time.min, tzinfo=local.tzinfo)
    return start.astimezone(UTC)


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
    now: datetime | None = None,
) -> Order:
    """Create one order, computing the total from the submitted line.

    Free text is valid; when ``book_id`` names an existing work it is stored on
    the line item so a later story can link the order to the catalog. The
    caller has already been warned about a same-phone order unless
    ``confirm_duplicate`` is true.
    """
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
    return order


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


def order_payload(order: Order) -> dict[str, Any]:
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
    }


def order_payload_list(orders: list[Order]) -> dict[str, Any]:
    items = [order_payload(order) for order in orders]
    return {"items": items, "empty": not items}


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
