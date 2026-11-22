"""Story 1.2 seed fixture contract.

The fixture catalog is the substrate every downstream R1 test builds on. It
must load repeatably (a second run changes nothing), represent all three stock
states, carry real edition chains, and mix Arabic/French titles.
"""

from app.db import Base
from app.models.catalog import Author, Book, Category, Edition
from app.models.change_log import ChangeLog
from app.models.enums import ActorKind, StockState
from app.seed import SEED_WORKS, seed_catalog
from sqlalchemy import func, select
from sqlalchemy.orm import Session


def _count(session: Session, model: type[Base]) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


def test_seed_loads_a_representative_catalog(db_session: Session) -> None:
    report = seed_catalog(db_session)
    db_session.commit()

    assert report.books_created >= 30
    assert _count(db_session, Book) >= 30
    assert _count(db_session, Category) >= 2
    assert _count(db_session, Author) >= 2

    # Mixed Arabic/French catalog titles.
    french_titles = db_session.scalar(
        select(func.count()).select_from(Book).where(Book.title_fr.is_not(None))
    )
    assert (french_titles or 0) > 0
    assert all(work.title_ar.strip() for work in SEED_WORKS)

    states = set(db_session.scalars(select(Edition.stock_state)).all())
    assert states == {
        StockState.AVAILABLE,
        StockState.ON_ORDER,
        StockState.OUT_OF_PRINT,
    }

    # Edition chains: at least three successors, and one current edition per work.
    successors = db_session.scalar(
        select(func.count()).select_from(Edition).where(Edition.supersedes_edition_id.is_not(None))
    )
    assert (successors or 0) >= 3
    assert _count(db_session, Edition) > _count(db_session, Book)

    books = db_session.scalars(select(Book)).all()
    for book in books:
        current = [edition for edition in book.editions if edition.is_current]
        assert len(current) == 1, f"{book.title_ar} must have exactly one current edition"
        assert current[0].is_published is True


def test_seed_is_repeatable_and_logged_as_system(db_session: Session) -> None:
    first = seed_catalog(db_session)
    db_session.commit()
    counts = (
        _count(db_session, Book),
        _count(db_session, Edition),
        _count(db_session, ChangeLog),
    )

    second = seed_catalog(db_session)
    db_session.commit()

    assert second.books_created == 0
    assert second.books_skipped == first.books_created
    assert counts == (
        _count(db_session, Book),
        _count(db_session, Edition),
        _count(db_session, ChangeLog),
    )

    rows = db_session.scalars(select(ChangeLog)).all()
    assert rows
    assert all(row.actor_id is None and row.actor_kind is ActorKind.SYSTEM for row in rows)
    assert all(
        not isinstance(value, (dict, list))
        for row in rows
        for value in row.payload.values()
    )
