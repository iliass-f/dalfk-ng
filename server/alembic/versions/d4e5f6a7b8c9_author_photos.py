"""Author portraits through the media pipeline (Story 1.14).

Adds ``ingest_jobs.author_id`` (an author photo is a distinct target, exactly
one of edition/author set) and extends the ``media_kind`` check constraint with
``author_photo``. SQLite cannot alter a CHECK in place, so the batch operation
rebuilds the table — the migration is tested against a scratch database.

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-11-23
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "d4e5f6a7b8c9"
down_revision = "c3d4e5f6a7b8"
branch_labels = None
depends_on = None

_MEDIA_KINDS = "('cover_front', 'cover_back', 'summary', 'author_photo')"
_OLD_MEDIA_KINDS = "('cover_front', 'cover_back', 'summary')"


def _check() -> str:
    # ``op.f`` marks the name final so the project's naming convention does
    # not prefix it a second time inside a batch operation.
    return op.f("ck_ingest_jobs_media_kind")


def _fk() -> str:
    return op.f("fk_ingest_jobs_author_id_authors")


def _index() -> str:
    return op.f("ix_ingest_jobs_author_id")


def upgrade() -> None:
    with op.batch_alter_table("ingest_jobs", recreate="always") as batch:
        batch.drop_constraint(_check(), type_="check")
        batch.add_column(sa.Column("author_id", sa.Integer(), nullable=True))
        batch.create_foreign_key(
            _fk(), "authors", ["author_id"], ["id"], ondelete="SET NULL"
        )
        batch.create_index(_index(), ["author_id"], unique=False)
        batch.create_check_constraint(
            _check(), f"media_kind IN {_MEDIA_KINDS}"
        )


def downgrade() -> None:
    with op.batch_alter_table("ingest_jobs", recreate="always") as batch:
        batch.drop_constraint(_check(), type_="check")
        batch.drop_index(_index())
        batch.drop_constraint(_fk(), type_="foreignkey")
        batch.drop_column("author_id")
        batch.create_check_constraint(
            _check(), f"media_kind IN {_OLD_MEDIA_KINDS}"
        )
