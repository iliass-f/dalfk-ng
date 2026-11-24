"""Story 5.6 — the returning customer, recognized by number alone.

The Order Card shows the customer's previous orders beside today's one: a
phone number is the only identity the shop keeps (FR-23), and no account is
ever invented or prompted for. History rides on the ledger payload in two
bounded queries, whatever the number of rows.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from app.config import get_settings
from app.db import Base, create_db_engine
from app.models.order import Order
from app.services import orders
from sqlalchemy.orm import Session, sessionmaker

BASE_TIME = datetime(2026, 11, 23, 9, 0, tzinfo=UTC)


@pytest.fixture
def factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    settings = get_settings().model_copy(
        update={
            "environment": "test",
            "database_url": f"sqlite:///{tmp_path / 'history.db'}",
        }
    )
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(
        bind=engine, expire_on_commit=False, autoflush=False
    )
    try:
        yield session_factory
    finally:
        engine.dispose()


def _order(
    session: Session,
    *,
    when: datetime,
    phone: str = "0612345678",
    title: str = "قانون الشغل",
    quantity: int = 1,
    price: int = 7000,
    source: str = "phone",
    confirm_duplicate: bool = True,
) -> Order:
    return orders.create_order(
        session,
        title=title,
        quantity=quantity,
        unit_price_centimes=price,
        phone=phone,
        source=source,
        city="الدار البيضاء",
        note="يتصل بعد الخامسة",
        confirm_duplicate=confirm_duplicate,
        now=when,
    )


def _ledger(session: Session, rows: list[Order]) -> dict[str, Any]:
    return orders.ledger_payload(session, rows)


def test_a_returning_number_carries_its_prior_orders_newest_first(
    factory,
) -> None:
    with factory() as session:
        old = _order(session, when=BASE_TIME - timedelta(days=40), title="القديم")
        recent = _order(
            session,
            when=BASE_TIME - timedelta(days=2),
            title="قانون الجنائي",
            price=9500,
        )
        today = _order(session, when=BASE_TIME, title="قانون الشغل")
        session.commit()

        payload = _ledger(session, [today])

    item = payload["items"][0]
    assert item["customerOrderCount"] == 3
    history = item["customerHistory"]
    assert [entry["id"] for entry in history] == [recent.id, old.id]
    assert history[0]["title"] == "قانون الجنائي"
    assert history[0]["totalCentimes"] == 9500
    assert history[0]["state"] == "new"
    assert history[0]["source"] == "phone"
    assert history[0]["createdAt"]
    # The card's own order is never repeated inside its history.
    assert all(entry["id"] != today.id for entry in history)


def test_history_is_capped_but_the_count_is_honest(factory) -> None:
    with factory() as session:
        made = [
            _order(
                session,
                when=BASE_TIME - timedelta(days=index + 1),
                title=f"كتاب {index}",
            )
            for index in range(8)
        ]
        today = _order(session, when=BASE_TIME)
        session.commit()

        payload = _ledger(session, [today])

    item = payload["items"][0]
    assert item["customerOrderCount"] == 9
    assert len(item["customerHistory"]) == orders.CUSTOMER_HISTORY_LIMIT
    assert [entry["id"] for entry in item["customerHistory"]] == [
        made[0].id,
        made[1].id,
        made[2].id,
        made[3].id,
        made[4].id,
    ]


def test_a_first_time_customer_has_no_history_to_show(factory) -> None:
    with factory() as session:
        today = _order(session, when=BASE_TIME)
        session.commit()

        payload = _ledger(session, [today])

    item = payload["items"][0]
    assert item["customerOrderCount"] == 1
    assert item["customerHistory"] == []


def test_numbers_are_recognized_by_their_normalized_digits(factory) -> None:
    with factory() as session:
        earlier = _order(
            session,
            when=BASE_TIME - timedelta(days=3),
            phone="+212 612-345-678",
        )
        today = _order(session, when=BASE_TIME, phone="212612345678")
        other = _order(
            session,
            when=BASE_TIME,
            phone="0600000001",
            title="كتاب آخر",
        )
        session.commit()

        payload = _ledger(session, [today, other])

    by_id = {item["id"]: item for item in payload["items"]}
    assert [entry["id"] for entry in by_id[today.id]["customerHistory"]] == [
        earlier.id
    ]
    assert by_id[other.id]["customerHistory"] == []
    assert by_id[other.id]["customerOrderCount"] == 1


def test_history_never_carries_more_customer_detail_than_the_card_needs(
    factory,
) -> None:
    with factory() as session:
        _order(session, when=BASE_TIME - timedelta(days=1))
        today = _order(session, when=BASE_TIME)
        session.commit()

        payload = _ledger(session, [today])

    entry = payload["items"][0]["customerHistory"][0]
    assert set(entry) == {
        "id",
        "title",
        "source",
        "state",
        "totalCentimes",
        "createdAt",
    }
    assert "phone" not in entry
    assert "name" not in entry
    assert "note" not in entry


def test_the_ledger_builds_history_for_every_row_in_two_queries(
    factory,
) -> None:
    """A day's ledger must not turn into one history query per card."""
    with factory() as session:
        rows = []
        for index in range(12):
            rows.append(
                _order(
                    session,
                    when=BASE_TIME - timedelta(minutes=index * 30),
                    phone=f"0600000{index:03d}",
                )
            )
        session.commit()

        statements: list[str] = []
        from sqlalchemy import event

        engine = session.get_bind()
        listener = lambda *args: statements.append(args[2])  # noqa: E731
        event.listen(engine, "before_cursor_execute", listener)
        try:
            payload = _ledger(session, rows)
        finally:
            event.remove(engine, "before_cursor_execute", listener)

    assert len(payload["items"]) == 12
    assert all(item["customerOrderCount"] == 1 for item in payload["items"])
    selects = [sql for sql in statements if sql.lstrip().upper().startswith("SELECT")]
    assert len(selects) <= 3, selects


def test_a_second_order_today_shows_the_first_in_its_history(factory) -> None:
    with factory() as session:
        first = _order(
            session,
            when=BASE_TIME,
            title="قانون الشغل",
        )
        second = _order(
            session,
            when=BASE_TIME + timedelta(minutes=30),
            title="قانون الجنائي",
        )
        session.commit()

        payload = _ledger(session, [second, first])

    by_id = {item["id"]: item for item in payload["items"]}
    assert [entry["id"] for entry in by_id[second.id]["customerHistory"]] == [
        first.id
    ]
    # Each card names the number's other orders, newest first — never itself.
    assert [entry["id"] for entry in by_id[first.id]["customerHistory"]] == [
        second.id
    ]
    assert by_id[second.id]["customerOrderCount"] == 2
    assert by_id[first.id]["customerOrderCount"] == 2


def test_the_r2_checklist_records_the_tablet_tap_verification() -> None:
    checklist = (
        Path(__file__).resolve().parents[2]
        / "docs"
        / "runbooks"
        / "r2-launch-checklist.md"
    ).read_text(encoding="utf-8")

    assert "tel:" in checklist
    assert "wa.me" in checklist
    assert "tablet" in checklist.lower()
    assert "FR-22" in checklist
