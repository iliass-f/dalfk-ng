"""Brand media for the About page (Story 1.17).

The legacy books photo is site-owned: it has no edition or author to hang off.
Adds the ``site_assets`` table (stable key → hash-versioned pipeline path and
intrinsic size), links an ingest job to a site-asset key, and extends the
``media_kind`` check constraint with ``brand_photo``. SQLite cannot alter a
CHECK in place, so the batch operation rebuilds ``ingest_jobs``.

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-11-23
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "e5f6a7b8c9d0"
down_revision = "d4e5f6a7b8c9"
branch_labels = None
depends_on = None

_MEDIA_KINDS = (
    "('cover_front', 'cover_back', 'summary', 'author_photo', 'brand_photo')"
)
_OLD_MEDIA_KINDS = "('cover_front', 'cover_back', 'summary', 'author_photo')"


def _check() -> str:
    return op.f("ck_ingest_jobs_media_kind")


def upgrade() -> None:
    op.create_table(
        "site_assets",
        sa.Column("key", sa.String(length=60), nullable=False),
        sa.Column(
            "media_kind",
            sa.Enum(
                "cover_front",
                "cover_back",
                "summary",
                "author_photo",
                "brand_photo",
                name="media_kind",
                native_enum=False,
                create_constraint=True,
                length=24,
            ),
            nullable=False,
            server_default="brand_photo",
        ),
        sa.Column("path", sa.String(length=300), nullable=False),
        sa.Column("hash", sa.String(length=16), nullable=True),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("verified", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_site_assets")),
    )

    with op.batch_alter_table("ingest_jobs", recreate="always") as batch:
        batch.drop_constraint(_check(), type_="check")
        batch.add_column(sa.Column("site_asset_key", sa.String(length=60), nullable=True))
        batch.create_index(
            op.f("ix_ingest_jobs_site_asset_key"),
            ["site_asset_key"],
            unique=False,
        )
        batch.create_check_constraint(_check(), f"media_kind IN {_MEDIA_KINDS}")


def downgrade() -> None:
    with op.batch_alter_table("ingest_jobs", recreate="always") as batch:
        batch.drop_constraint(_check(), type_="check")
        batch.drop_index(op.f("ix_ingest_jobs_site_asset_key"))
        batch.drop_column("site_asset_key")
        batch.create_check_constraint(_check(), f"media_kind IN {_OLD_MEDIA_KINDS}")

    op.drop_table("site_assets")
