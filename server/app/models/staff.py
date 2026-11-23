"""Named staff accounts (Story 2.1 / FR-13).

Two ways in, one row: a helper signs in with account name + TOTP only; the
owner additionally has an Argon2id password hash. There is deliberately no
roles/permissions table — `can_manage_users` is the single flag the boss and
the uncle hold, and every account is a first-class named actor in `change_log`.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import TimestampMixin


class StaffAccount(TimestampMixin, Base):
    __tablename__ = "staff_accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Stored lower-cased; the service normalizes before every lookup.
    account_name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    totp_secret: Mapped[str | None] = mapped_column(String(64))
    # Owner-only. NULL on every helper account, and the service never sets it
    # for a non-owner.
    password_hash: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    can_manage_users: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Owner recovery (Story 2.7). Helpers have neither: their path is a
    # manager-issued QR, never email.
    email: Mapped[str | None] = mapped_column(String(254))
    recovery_token_hash: Mapped[str | None] = mapped_column(String(64))
    recovery_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
