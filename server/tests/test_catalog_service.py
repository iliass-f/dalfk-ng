"""Story 1.2 service contract: mutations are logged and the graph stays acyclic.

These tests exercise the real catalog service over the real schema fixture. The
point is not coverage breadth but the two invariants downstream stories depend
on: a committed mutation always carries a flat change-log row, and a rejected
supersession writes nothing at all.
"""

import pytest
from app.models.catalog import Book, Edition
from app.models.change_log import ChangeLog
from app.models.enums import ActorKind, AttributionKind, StockState
from app.services import catalog, change_log
from sqlalchemy import func, select
from sqlalchemy.orm import Session


def _fixture(session: Session) -> tuple[Book, Edition, Edition]:
    category = catalog.create_category(session, slug="civil-law", name_ar="القانون المدني")
    author = catalog.create_author(session, slug="author-one", name_ar="عبد الله المرابط")
    book = catalog.create_book(
        session,
        title_ar="القانون المدني المغربي",
        title_fr="Le Code civil marocain",
        category=category,
        authors=[author],
    )
    first = catalog.create_edition(
        session,
        book,
        slug="code-civil-2021",
        edition_number=1,
        price_centimes=10500,
        stock_state=StockState.OUT_OF_PRINT,
    )
    second = catalog.create_edition(
        session,
        book,
        slug="code-civil-2024",
        edition_number=2,
        price_centimes=12000,
        stock_state=StockState.AVAILABLE,
    )
    return book, first, second


def test_every_service_mutation_appends_a_flat_system_log_row(db_session: Session) -> None:
    _, first, _ = _fixture(db_session)
    catalog.publish_edition(db_session, first)
    catalog.set_stock_state(db_session, first, StockState.ON_ORDER)
    db_session.commit()

    rows = db_session.scalars(select(ChangeLog)).all()
    events = {row.event for row in rows}
    assert {"edition_published", "stock_changed"} <= events

    stock_row = db_session.scalars(
        select(ChangeLog).where(ChangeLog.event == "stock_changed")
    ).one()
    assert stock_row.payload == {"from": "out_of_print", "to": "on_order"}
    assert stock_row.actor_id is None
    assert stock_row.actor_kind is ActorKind.SYSTEM
    assert stock_row.occurred_at is not None

    for row in rows:
        for value in row.payload.values():
            # Flat payloads: never an embedded object or list of objects.
            assert not isinstance(value, (dict, list)), (row.event, row.payload)


def test_nested_change_log_payload_is_rejected_before_it_is_stored(db_session: Session) -> None:
    with pytest.raises(ValueError, match="flat JSON scalar"):
        change_log.append(db_session, "stock_changed", payload={"detail": {"to": "available"}})

    assert db_session.scalar(select(func.count()).select_from(ChangeLog)) == 0


def test_supersession_cycle_is_rejected_and_writes_nothing(db_session: Session) -> None:
    _, first, second = _fixture(db_session)
    catalog.set_supersedes(db_session, first, second)
    db_session.commit()

    logs_before = db_session.scalar(select(func.count()).select_from(ChangeLog))

    with pytest.raises(catalog.CatalogError) as exc_info:
        catalog.set_supersedes(db_session, second, first)

    assert exc_info.value.code == "supersession_cycle"
    assert any("\u0600" <= char <= "\u06ff" for char in exc_info.value.message_ar)
    # The failing call neither assigns the relation nor appends a log row.
    db_session.rollback()
    db_session.expire_all()

    reloaded = db_session.get(Edition, second.id)
    assert reloaded is not None
    assert reloaded.supersedes_edition_id is None
    assert db_session.scalar(select(func.count()).select_from(ChangeLog)) == logs_before


def test_self_and_cross_book_supersession_are_rejected(db_session: Session) -> None:
    _, first, _ = _fixture(db_session)

    with pytest.raises(catalog.CatalogError) as self_error:
        catalog.set_supersedes(db_session, first, first)
    assert self_error.value.code == "supersession_self"

    other_book = catalog.create_book(db_session, title_ar="كتاب آخر")
    other = catalog.create_edition(
        db_session,
        other_book,
        slug="other-2024",
        edition_number=1,
        price_centimes=7000,
    )

    with pytest.raises(catalog.CatalogError) as cross_error:
        catalog.set_supersedes(db_session, first, other)
    assert cross_error.value.code == "supersession_cross_book"


def test_price_must_be_an_integer_number_of_centimes(db_session: Session) -> None:
    book = catalog.create_book(db_session, title_ar="كتاب")

    with pytest.raises(catalog.CatalogError) as exc_info:
        catalog.create_edition(
            db_session,
            book,
            slug="float-price",
            edition_number=1,
            price_centimes=70.0,  # pyright: ignore[reportArgumentType]
        )

    assert exc_info.value.code == "price_not_integer"


def test_attribution_name_is_required_for_distributed_works(db_session: Session) -> None:
    with pytest.raises(catalog.CatalogError) as exc_info:
        catalog.create_book(
            db_session,
            title_ar="كتاب موزّع",
            attribution_kind=AttributionKind.DISTRIBUTED_FOR,
        )

    assert exc_info.value.code == "attribution_name_required"


def test_exactly_one_current_edition_per_book(db_session: Session) -> None:
    _, first, second = _fixture(db_session)
    catalog.publish_edition(db_session, first)
    catalog.publish_edition(db_session, second)

    catalog.set_current_edition(db_session, first)
    catalog.set_current_edition(db_session, second)
    db_session.commit()

    current = db_session.scalars(
        select(Edition).where(Edition.book_id == first.book_id, Edition.is_current.is_(True))
    ).all()
    assert [edition.id for edition in current] == [second.id]


def test_change_log_and_analytics_are_append_only(db_session: Session) -> None:
    change_log.append(db_session, "edition_published")
    change_log.append_analytics(db_session, "qr_scan", payload={"surface": "poster"})
    db_session.commit()

    row = db_session.scalars(select(ChangeLog)).one()
    row.event = "tampered"
    with pytest.raises(RuntimeError, match="append-only"):
        db_session.flush()
    db_session.rollback()
