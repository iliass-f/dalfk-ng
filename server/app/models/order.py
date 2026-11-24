"""The Order Ledger (Story 5.1) — one row per order, nothing more.

Customer data stays minimal (DR-3/NFR-17): name, phone, city and note. The
line items and the server-computed ``total_centimes`` are the preparer's
guidance; no payment, card, transaction or account field exists anywhere in
the schema. ``state`` and ``source`` are closed vocabularies stored as
lowercase strings.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Enum,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import TimestampMixin
from app.models.enums import OrderSource, OrderState, enum_values


class Order(TimestampMixin, Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("total_centimes >= 0", name="total_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str | None] = mapped_column(String(120))
    # Story 5.9 — nullable: a deleted customer leaves the order as anonymous
    # sales history, and its place in the ledger no longer names anyone.
    phone: Mapped[str | None] = mapped_column(String(32), index=True)
    city: Mapped[str | None] = mapped_column(String(120))
    note: Mapped[str | None] = mapped_column(Text)

    # One or more flat line items: title, optional book_id, quantity, unit price
    # and line total in integer centimes. Free text is valid; the book can be
    # attached later without losing the order.
    line_items: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )

    source: Mapped[OrderSource] = mapped_column(
        Enum(
            OrderSource,
            name="order_source",
            native_enum=False,
            length=16,
            create_constraint=True,
            values_callable=lambda enum: enum_values(enum),
            validate_strings=True,
        ),
        nullable=False,
        default=OrderSource.PHONE,
    )
    state: Mapped[OrderState] = mapped_column(
        Enum(
            OrderState,
            name="order_state",
            native_enum=False,
            length=16,
            create_constraint=True,
            values_callable=lambda enum: enum_values(enum),
            validate_strings=True,
        ),
        nullable=False,
        default=OrderState.NEW,
    )

    total_centimes: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )

    # Story 5.2 — one timestamp per operational state, set by its one tap.
    contacted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    prepared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancel_reason: Mapped[str | None] = mapped_column(Text)

    # Story 5.9 — when the personal identifiers were removed, either on the
    # customer's request or by the 24-month retention job. A non-null value
    # means name/phone/city/note are gone and the row is anonymous statistics.
    anonymized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
