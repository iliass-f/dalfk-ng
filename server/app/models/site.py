"""Site-owned pipeline assets — the About page's brand photo (Story 1.17).

Covers and summaries hang off an edition, portraits off an author. A brand
photo belongs to the site itself, so it keeps its pipeline provenance on a
small keyed row: the ingest runner writes the hash-versioned path, the
intrinsic dimensions and the verification result. The builder reads this row
through the internal API and never invents a media URL.
"""

from __future__ import annotations

from sqlalchemy import Boolean, Enum, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import TimestampMixin
from app.models.enums import MediaKind, enum_values


class SiteAsset(TimestampMixin, Base):
    __tablename__ = "site_assets"

    # A stable, code-owned key (``about-books``) — never user input.
    key: Mapped[str] = mapped_column(String(60), primary_key=True)

    media_kind: Mapped[MediaKind] = mapped_column(
        Enum(
            MediaKind,
            name="media_kind",
            native_enum=False,
            length=24,
            create_constraint=True,
            values_callable=lambda enum: enum_values(enum),
            validate_strings=True,
        ),
        nullable=False,
        default=MediaKind.BRAND_PHOTO,
        server_default=MediaKind.BRAND_PHOTO.value,
    )

    path: Mapped[str] = mapped_column(String(300), nullable=False)
    hash: Mapped[str | None] = mapped_column(String(16))
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)

    # NFR-8's per-ingest check: the stored image was reopened and decoded.
    verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0"
    )
