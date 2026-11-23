"""Admin catalog reads (Story 2.2) — the one list behind ``/api/admin/books``.

Admin truth is deliberately wider than public truth: drafts and the neutral
``unknown`` stock state must be visible here, because staff need to find work
that is not finished. The public listing rules (``services/listing.py``) stay
untouched so an admin read can never leak a draft onto the public site.

This module is read-only. Every catalog mutation lives in
``services/catalog.py`` so attribution and ``change_log`` stay in one place.
"""

from __future__ import annotations

from math import ceil
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.catalog import Author, Book, Edition
from app.models.enums import StockState

PER_PAGE = 25
MAX_QUERY_LENGTH = 120


def _latest_edition(book: Book) -> Edition | None:
    """The edition staff are working on.

    The public site follows the single ``is_current`` flag; the admin list also
    has to find a book whose draft edition is not current yet, so it falls back
    to the highest edition number. No index or ordering work happens in SQL —
    one relationship load serves the row.
    """
    for edition in book.editions:
        if edition.is_current:
            return edition
    if not book.editions:
        return None
    return max(book.editions, key=lambda candidate: candidate.edition_number)


def _row(book: Book) -> dict[str, Any]:
    edition = _latest_edition(book)
    authors = book.authors
    return {
        "id": book.id,
        "titleAr": book.title_ar,
        "titleFr": book.title_fr,
        "authorLine": "، ".join(author.name_ar for author in authors) if authors else "",
        "categoryName": book.category.name_ar if book.category is not None else None,
        "editionCount": len(book.editions),
        "edition": (
            {
                "id": edition.id,
                "slug": edition.slug,
                "editionNumber": edition.edition_number,
                # The admin sees the neutral draft state too (Story 2.4).
                "stockState": StockState(edition.stock_state).value,
                "isPublished": bool(edition.is_published),
                "priceCentimes": edition.price_centimes,
                "printYear": edition.print_date.year if edition.print_date else None,
            }
            if edition is not None
            else None
        ),
        "updatedAt": book.updated_at.isoformat() if book.updated_at else None,
    }


def _conditions(query: str | None) -> list[Any]:
    if not query:
        return []
    term = query.strip()[:MAX_QUERY_LENGTH]
    if not term:
        return []
    # Arabic titles, French titles and author names all find the same row.
    # ``autoescape`` keeps a literal % or _ from turning into a wildcard.
    return [
        or_(
            Book.title_ar.contains(term, autoescape=True),
            Book.title_fr.contains(term, autoescape=True),
            Book.authors.any(Author.name_ar.contains(term, autoescape=True)),
            Book.authors.any(Author.name_fr.contains(term, autoescape=True)),
        )
    ]


def books_page(
    session: Session,
    *,
    query: str | None = None,
    page: int = 1,
    per_page: int = PER_PAGE,
) -> dict[str, Any]:
    """One stable page of books, newest-work-first is deliberately not used.

    Stable alphabetical ordering means pagination never shuffles between
    requests and a staff member always finds a title where they left it.
    """
    page = max(1, page)
    per_page = max(1, per_page)
    conditions = _conditions(query)

    total_items = int(
        session.scalar(select(func.count(Book.id)).where(*conditions)) or 0
    )
    total_pages = max(1, ceil(total_items / per_page))
    # A stale bookmark on page 40 lands on the last real page, never a false
    # "no books" state.
    page = min(page, total_pages)

    rows = session.scalars(
        select(Book)
        .where(*conditions)
        .order_by(Book.title_ar.asc(), Book.id.asc())
        .offset((page - 1) * per_page)
        .limit(per_page)
        .options(
            joinedload(Book.category),
            selectinload(Book.authors),
            selectinload(Book.editions),
        )
    ).unique()

    return {
        "items": [_row(book) for book in rows],
        "page": page,
        "perPage": per_page,
        "totalItems": total_items,
        "totalPages": total_pages,
        "query": (query or "").strip()[:MAX_QUERY_LENGTH],
    }
