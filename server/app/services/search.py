"""Legal-structure search over the catalog (Story 1.9 / FR-6).

SQLite FTS5 holds one row per *work* with Arabic-normalized title, authors,
category and description text. Normalization runs once at index time and once
per query, so «القانون» finds «القانونُ» and every folded alef form. Results
are grouped by the work's ``legal_role`` — the law itself, its commentaries,
related doctrine — with counts the UI can label.

The index is rebuilt lazily: ``search_index_meta.last_change_id`` is compared
with the latest ``change_log`` row, so a published/edited book is searchable on
the next query without a background job. Rebuilds are cheap at catalog size
and stay inside the single-writer discipline.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.catalog import Book, Edition
from app.models.change_log import ChangeLog
from app.models.enums import LegalRole, StockState
from app.services import description as description_service
from app.services import listing

ROLE_ORDER: tuple[LegalRole, ...] = (
    LegalRole.CODE,
    LegalRole.COMMENTARY,
    LegalRole.DOCTRINE,
)
PER_ROLE_LIMIT = 24

# Arabic tashkeel, Quranic marks and the tatweel elongation character.
_DIACRITICS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640]")
_NON_WORD = re.compile(r"[^\w\s]", re.UNICODE)
_WHITESPACE = re.compile(r"\s+")
_ALEF_FORMS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})


def normalize_arabic(value: str | None) -> str:
    """Fold Arabic orthography for both the FTS index and every query.

    Diacritics/tatweel are stripped, alef forms fold to ا, ى folds to ي and ة
    to ه, punctuation becomes a space, and Latin is lowercased. The text is
    normalized to NFKC first so presentation forms behave like their letters.
    """
    if not value:
        return ""
    normalized = unicodedata.normalize("NFKC", value).translate(_ALEF_FORMS)
    normalized = _DIACRITICS.sub("", normalized)
    normalized = _NON_WORD.sub(" ", normalized)
    return _WHITESPACE.sub(" ", normalized).strip().lower()


def _fts_query(value: str) -> str | None:
    normalized = normalize_arabic(value)
    if not normalized:
        return None
    # A quoted phrase is the v1 "exact match": all words adjacent, no FTS
    # operators reachable from user input.
    return f'"{normalized}"'


def _ensure_schema(session: Session) -> None:
    """Create the FTS substrate in non-migrated databases (tests, dev)."""
    session.execute(
        text(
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
    )
    session.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS search_index_meta (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                last_change_id INTEGER,
                updated_at TEXT
            )
            """
        )
    )
    session.execute(
        text("INSERT OR IGNORE INTO search_index_meta (id, last_change_id) VALUES (1, NULL)")
    )


def _latest_revision(session: Session) -> int:
    return int(session.scalar(select(func.max(ChangeLog.id))) or 0)


def _indexed_revision(session: Session) -> int:
    value = session.execute(
        text("SELECT last_change_id FROM search_index_meta WHERE id = 1")
    ).scalar()
    return int(value or 0)


def rebuild_index(session: Session) -> int:
    """Recreate every FTS row from the current public catalog."""
    _ensure_schema(session)
    revision = _latest_revision(session)

    stmt = (
        select(Book)
        .where(
            Book.id.in_(
                select(Edition.book_id).where(
                    Edition.is_published.is_(True),
                    Edition.is_current.is_(True),
                    Edition.stock_state != StockState.UNKNOWN,
                )
            )
        )
        .options(
            selectinload(Book.authors),
            joinedload(Book.category),
        )
    )
    books = session.scalars(stmt).unique().all()

    session.execute(text("DELETE FROM search_books"))
    rows = []
    for book in books:
        author_text = " ".join(
            " ".join(part for part in (author.name_ar, author.name_fr) if part)
            for author in book.authors
        )
        category_text = (
            " ".join(
                part
                for part in (book.category.name_ar, book.category.name_fr)
                if part
            )
            if book.category is not None
            else ""
        )
        rows.append(
            {
                "book_id": book.id,
                "title": normalize_arabic(
                    f"{book.title_ar} {book.title_fr or ''}"
                ),
                "authors": normalize_arabic(author_text),
                "category": normalize_arabic(category_text),
                "description": normalize_arabic(
                    description_service.plain_text_excerpt(
                        description_service.sanitize_description(book.description),
                        limit=4000,
                    )
                ),
                "role": LegalRole(book.legal_role).value,
            }
        )

    if rows:
        session.execute(
            text(
                """
                INSERT INTO search_books
                    (book_id, title, authors, category, description, role)
                VALUES
                    (:book_id, :title, :authors, :category, :description, :role)
                """
            ),
            rows,
        )
    session.execute(
        text(
            """
            INSERT INTO search_index_meta (id, last_change_id, updated_at)
            VALUES (1, :revision, :updated_at)
            ON CONFLICT(id) DO UPDATE SET
                last_change_id = excluded.last_change_id,
                updated_at = excluded.updated_at
            """
        ),
        {"revision": revision, "updated_at": datetime.now(UTC).isoformat()},
    )
    return revision


def ensure_index(session: Session) -> None:
    """Rebuild only when the change log moved past the indexed revision."""
    _ensure_schema(session)
    if _indexed_revision(session) < _latest_revision(session):
        rebuild_index(session)


def search_catalog(
    session: Session, query: str, *, per_role: int = PER_ROLE_LIMIT
) -> dict[str, Any]:
    """Grouped, ranked search results plus the empty-state category shelf."""
    categories = [
        {
            "slug": category["slug"],
            "nameAr": category["nameAr"],
        }
        for category in listing.category_index(session)
        if category["bookCount"] > 0
    ][:3]

    empty = {
        "query": query.strip(),
        "totalItems": 0,
        "groups": [],
        "suggestedCategories": categories,
    }
    match = _fts_query(query)
    if match is None:
        return empty

    ensure_index(session)

    counts = {
        str(role): int(count)
        for role, count in session.execute(
            text(
                """
                SELECT role, count(*)
                FROM search_books
                WHERE search_books MATCH :match
                GROUP BY role
                """
            ),
            {"match": match},
        ).all()
    }

    ranked = session.execute(
        text(
            """
            SELECT book_id, role
            FROM search_books
            WHERE search_books MATCH :match
            ORDER BY bm25(search_books, 0.0, 10.0, 8.0, 6.0, 1.0, 0.1)
            LIMIT :limit
            """
        ),
        {"match": match, "limit": per_role * len(ROLE_ORDER)},
    ).all()

    ids_by_role: dict[str, list[int]] = {role.value: [] for role in ROLE_ORDER}
    for book_id, role in ranked:
        bucket = ids_by_role.setdefault(str(role), [])
        if len(bucket) < per_role:
            bucket.append(int(book_id))

    all_ids = {book_id for bucket in ids_by_role.values() for book_id in bucket}
    cards = listing.book_cards_by_id(session, all_ids)

    groups = []
    for role in ROLE_ORDER:
        items = [
            cards[book_id]
            for book_id in ids_by_role.get(role.value, [])
            if book_id in cards
        ]
        count = counts.get(role.value, 0)
        if count == 0 and not items:
            continue
        groups.append(
            {
                "role": role.value,
                "count": count,
                "items": items,
            }
        )

    total = sum(group["count"] for group in groups)
    if total == 0:
        return empty
    return {
        "query": query.strip(),
        "totalItems": total,
        "groups": groups,
        "suggestedCategories": categories,
    }
