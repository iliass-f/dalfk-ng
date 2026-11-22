"""The append-only product-events table (DR-3: no PII, no third parties).

Same grammar as the change log — past-tense names such as ``contact_tap``,
``qr_scan``, ``campaign_landing`` — but a different window: the admin stats
surface reads it, and no customer-identifying field is ever stored.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import AppendOnly, Base
from app.models.base import utc_now


class AnalyticsEvent(AppendOnly, Base):
    __tablename__ = "analytics_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    event: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, index=True
    )

    # The public path that produced the event; no query string is stored.
    path: Mapped[str | None] = mapped_column(String(500))

    # Flat JSON only: campaign tags, QR labels, surface names — never PII.
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
