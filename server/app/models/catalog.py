"""Catalog domain: books, editions, authors and categories.

The model follows ``books-as-unique-editions``: a :class:`Book` is the work
(title, authors, category, attribution) and an :class:`Edition` is one printed
edition of that work with its own public slug, price, stock state and place in
the supersession chain. Public pages are edition pages — that is what lets a
superseded edition keep a working archive URL and a one-tap successor link
(FR-3/FR-8) while the current edition stays canonical.

Every relation edge points from the newer edition to the one it supersedes
(``supersedes_edition_id``). The graph is a chain per work; the service layer
rejects any save that would close a cycle.
"""

from __future__ import annotations

from datetime import date

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.models.base import TimestampMixin
from app.models.enums import AttributionKind, LegalRole, StockState, enum_values


def _enum_values(enum_cls: type) -> list[str]:
    return enum_values(enum_cls)


book_authors = Table(
    "book_authors",
    Base.metadata,
    Column("book_id", ForeignKey("books.id", ondelete="CASCADE"), primary_key=True),
    Column("author_id", ForeignKey("authors.id", ondelete="CASCADE"), primary_key=True),
    Column("ordinal", Integer, nullable=False, default=0),
    Index("ix_book_authors_author_id", "author_id"),
)


class Category(TimestampMixin, Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    name_ar: Mapped[str] = mapped_column(String(200), nullable=False)
    name_fr: Mapped[str | None] = mapped_column(String(200))
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    books: Mapped[list[Book]] = relationship(back_populates="category")


class Author(TimestampMixin, Base):
    __tablename__ = "authors"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    name_ar: Mapped[str] = mapped_column(String(200), nullable=False)
    name_fr: Mapped[str | None] = mapped_column(String(200))
    bio: Mapped[str | None] = mapped_column(Text)
    photo_path: Mapped[str | None] = mapped_column(String(300))

    books: Mapped[list[Book]] = relationship(
        secondary=book_authors,
        back_populates="authors",
        order_by=book_authors.c.ordinal,
    )


class Book(TimestampMixin, Base):
    """The work — one title, its authors, its category, its attribution."""

    __tablename__ = "books"
    __table_args__ = (
        CheckConstraint(
            "attribution_kind NOT IN ('distributed_for', 'co_published') "
            "OR attribution_name IS NOT NULL",
            name="attribution_name_required",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title_ar: Mapped[str] = mapped_column(String(300), nullable=False)
    title_fr: Mapped[str | None] = mapped_column(String(300))
    description: Mapped[str | None] = mapped_column(Text)

    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), index=True
    )

    attribution_kind: Mapped[AttributionKind] = mapped_column(
        Enum(
            AttributionKind,
            name="attribution_kind",
            native_enum=False,
            length=24,
            create_constraint=True,
            values_callable=_enum_values,
            validate_strings=True,
        ),
        nullable=False,
        default=AttributionKind.PUBLISHED_BY,
        server_default=AttributionKind.PUBLISHED_BY.value,
    )
    attribution_name: Mapped[str | None] = mapped_column(String(200))

    # Search's legal-structure facet: the law itself, a commentary on it, or
    # related doctrine (FR-6). Defaults to doctrine for older rows.
    legal_role: Mapped[LegalRole] = mapped_column(
        Enum(
            LegalRole,
            name="legal_role",
            native_enum=False,
            length=16,
            create_constraint=True,
            values_callable=_enum_values,
            validate_strings=True,
        ),
        nullable=False,
        default=LegalRole.DOCTRINE,
        server_default=LegalRole.DOCTRINE.value,
    )

    category: Mapped[Category | None] = relationship(back_populates="books")
    authors: Mapped[list[Author]] = relationship(
        secondary=book_authors,
        back_populates="books",
        order_by=book_authors.c.ordinal,
    )
    editions: Mapped[list[Edition]] = relationship(
        back_populates="book",
        order_by="Edition.edition_number",
    )


class Edition(TimestampMixin, Base):
    """One printing of a book — the unit the public page renders."""

    __tablename__ = "editions"
    __table_args__ = (
        CheckConstraint("edition_number >= 1", name="edition_number_positive"),
        CheckConstraint("price_centimes >= 0", name="price_centimes_non_negative"),
        CheckConstraint("page_count IS NULL OR page_count > 0", name="page_count_positive"),
        CheckConstraint("width_mm IS NULL OR width_mm > 0", name="width_mm_positive"),
        CheckConstraint("height_mm IS NULL OR height_mm > 0", name="height_mm_positive"),
        # At most one current edition per work (FR-2/FR-8's single truth).
        Index(
            "uq_editions_book_id_current",
            "book_id",
            unique=True,
            sqlite_where=text("is_current = 1"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    book_id: Mapped[int] = mapped_column(
        ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # The public identity in URLs: /books/{slug}. One canonical URL per page.
    slug: Mapped[str] = mapped_column(String(180), unique=True, nullable=False)

    edition_number: Mapped[int] = mapped_column(Integer, nullable=False)
    print_date: Mapped[date | None] = mapped_column(Date)

    # Money is integer centimes everywhere (7000 = 70.00 MAD) — never a float.
    price_centimes: Mapped[int] = mapped_column(Integer, nullable=False)

    stock_state: Mapped[StockState] = mapped_column(
        Enum(
            StockState,
            name="stock_state",
            native_enum=False,
            length=24,
            create_constraint=True,
            values_callable=_enum_values,
            validate_strings=True,
        ),
        nullable=False,
        default=StockState.UNKNOWN,
        server_default=StockState.UNKNOWN.value,
    )

    isbn: Mapped[str | None] = mapped_column(String(20))
    page_count: Mapped[int | None] = mapped_column(Integer)
    width_mm: Mapped[int | None] = mapped_column(Integer)
    height_mm: Mapped[int | None] = mapped_column(Integer)

    cover_front_path: Mapped[str | None] = mapped_column(String(300))
    cover_back_path: Mapped[str | None] = mapped_column(String(300))
    summary_path: Mapped[str | None] = mapped_column(String(300))

    is_current: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # The newer edition points at the one it replaces. Never the reverse.
    supersedes_edition_id: Mapped[int | None] = mapped_column(
        ForeignKey("editions.id", ondelete="SET NULL"), index=True
    )

    book: Mapped[Book] = relationship(back_populates="editions")
    supersedes: Mapped[Edition | None] = relationship(
        remote_side="Edition.id", back_populates="superseded_by"
    )
    superseded_by: Mapped[list[Edition]] = relationship(back_populates="supersedes")
