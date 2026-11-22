"""The append-only catalog change log (the attribution and freshness spine).

Every catalog mutation writes exactly one row here, in the same transaction as
the mutation itself. Names are past tense (``edition_published``,
``stock_changed``) and the payload is flat JSON — ``{"from": ..., "to": ...}``,
never a nested object. The FR-32 what's-new shelf and the R3 Restock Radar read
this table; nothing silently mutates.

``actor_id`` is nullable until named staff accounts arrive (Story 2.1).
Seed/automation writes as ``system`` (``actor_id`` NULL, ``actor_kind``
``system``); staff writes carry both the id and ``staff``.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, CheckConstraint, DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import AppendOnly, Base
from app.models.base import utc_now
from app.models.enums import ActorKind, enum_values


def _enum_values(enum_cls: type) -> list[str]:
    return enum_values(enum_cls)


class ChangeLog(AppendOnly, Base):
    __tablename__ = "change_log"
    __table_args__ = (
        CheckConstraint(
            "actor_id IS NOT NULL OR actor_kind = 'system'",
            name="system_actor_has_no_id",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Past-tense event name: edition_published, stock_changed, user_created…
    event: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, index=True
    )

    actor_id: Mapped[int | None] = mapped_column(
        ForeignKey("staff_accounts.id", ondelete="SET NULL"), index=True
    )
    actor_kind: Mapped[ActorKind] = mapped_column(
        Enum(
            ActorKind,
            name="actor_kind",
            native_enum=False,
            length=16,
            create_constraint=True,
            values_callable=_enum_values,
            validate_strings=True,
        ),
        nullable=False,
        default=ActorKind.SYSTEM,
        server_default=ActorKind.SYSTEM.value,
    )

    # Nullable navigation context: log rows outlive the records they describe.
    book_id: Mapped[int | None] = mapped_column(
        ForeignKey("books.id", ondelete="SET NULL"), index=True
    )
    edition_id: Mapped[int | None] = mapped_column(
        ForeignKey("editions.id", ondelete="SET NULL"), index=True
    )

    # Flat JSON only — services reject nested objects before they reach here.
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
