"""Named staff accounts and attributed change-log actors (Story 2.1).

Adds ``staff_accounts`` with the single ``can_manage_users`` flag (no
roles/permissions tables anywhere) and links ``change_log.actor_id`` to those
accounts so every staff mutation is attributed. Existing rows have NULL actor
ids and stay system-authored.

Revision ID: b1c2d3e4f5a6
Revises: 9a1c2d3e4f50
Create Date: 2026-11-22
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "b1c2d3e4f5a6"
down_revision = "9a1c2d3e4f50"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "staff_accounts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("account_name", sa.String(length=80), nullable=False),
        sa.Column("totp_secret", sa.String(length=64), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("can_manage_users", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("failed_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_staff_accounts")),
        sa.UniqueConstraint("account_name", name=op.f("uq_staff_accounts_account_name")),
    )

    with op.batch_alter_table("change_log", schema=None) as batch_op:
        batch_op.create_foreign_key(
            op.f("fk_change_log_actor_id_staff_accounts"),
            "staff_accounts",
            ["actor_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("change_log", schema=None) as batch_op:
        batch_op.drop_constraint(
            op.f("fk_change_log_actor_id_staff_accounts"), type_="foreignkey"
        )
    op.drop_table("staff_accounts")
