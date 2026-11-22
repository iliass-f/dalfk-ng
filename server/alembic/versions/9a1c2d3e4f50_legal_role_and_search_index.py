"""Legal-structure facet and the FTS5 search index (Story 1.9).

The FTS table is populated by ``app.services.search`` with Arabic-normalized
text, not by SQL triggers: normalization lives in Python once, at index time,
and the same function normalizes every query. ``search_index_meta`` records the
change-log revision the index reflects so a search rebuilds lazily after a
catalog change instead of on every request.

Revision ID: 9a1c2d3e4f50
Revises: 6fcb73379e51
Create Date: 2026-11-22
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "9a1c2d3e4f50"
down_revision = "6fcb73379e51"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("books", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "legal_role",
                sa.String(length=16),
                server_default="doctrine",
                nullable=False,
            )
        )
        batch_op.create_check_constraint(
            op.f("ck_books_legal_role"),
            "legal_role IN ('code', 'commentary', 'doctrine')",
        )

    op.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS search_books USING fts5(
            book_id UNINDEXED,
            title,
            authors,
            category,
            description,
            role UNINDEXED,
            tokenize = 'unicode61 remove_diacritics 2'
        )
        """
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS search_index_meta (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            last_change_id INTEGER,
            updated_at TEXT
        )
        """
    )
    op.execute(
        "INSERT OR IGNORE INTO search_index_meta (id, last_change_id) VALUES (1, NULL)"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS search_books")
    op.execute("DROP TABLE IF EXISTS search_index_meta")
    with op.batch_alter_table("books", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_books_legal_role"), type_="check")
        batch_op.drop_column("legal_role")
