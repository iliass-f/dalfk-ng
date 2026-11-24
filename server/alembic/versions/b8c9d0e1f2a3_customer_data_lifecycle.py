"""Customer data lifecycle schema (Story 5.9, NFR-17).

A deleted customer leaves no identifiers on the live row: ``phone`` becomes
nullable and the four fields are cleared. ``anonymized_at`` records when, so
the retention job is idempotent and the ledger can render an honest
«بيانات العميل محذوفة» state.

Revision ID: b8c9d0e1f2a3
Revises: a7b8c9d0e1f2
Create Date: 2026-11-24
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "b8c9d0e1f2a3"
down_revision = "a7b8c9d0e1f2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("orders", schema=None) as batch_op:
        batch_op.alter_column(
            "phone",
            existing_type=sa.String(32),
            nullable=True,
        )
        batch_op.add_column(
            sa.Column("anonymized_at", sa.DateTime(timezone=True), nullable=True)
        )


def downgrade() -> None:
    # A restored anonymized row has no phone; give it a neutral placeholder
    # before the column becomes NOT NULL again.
    op.execute("UPDATE orders SET phone = 'deleted' WHERE phone IS NULL")
    with op.batch_alter_table("orders", schema=None) as batch_op:
        batch_op.drop_column("anonymized_at")
        batch_op.alter_column(
            "phone",
            existing_type=sa.String(32),
            nullable=False,
        )
