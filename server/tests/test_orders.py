"""Story 5.1 — the order ledger's data and service contract.

The ledger is the shop's memory: one row per order, a server-computed total in
integer centimes, and nothing else. These tests pin the inventory (no payment
data anywhere), the quick-add totals, attribution, duplicate detection and the
today-only list that the admin screen renders.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from app.config import get_settings
from app.db import Base, create_db_engine
from app.models.catalog import Book
from app.models.change_log import ChangeLog
from app.models.order import Order
from app.seed import seed_catalog
from app.services import orders, staff
from sqlalchemy import Float, Integer, inspect, select
from sqlalchemy.orm import Session, sessionmaker

SERVER_ROOT = Path(__file__).resolve().parents[1]
PAYMENT_WORDS = ("payment", "card", "iban", "paid", "refund", "transaction", "checkout")


def _upgrade_head(db_path: Path) -> None:
    config = Config(str(SERVER_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVER_ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    command.upgrade(config, "head")


@pytest.fixture
def factory(tmp_path) -> Iterator[sessionmaker[Session]]:
    settings = get_settings().model_copy(
        update={
            "environment": "test",
            "database_url": f"sqlite:///{tmp_path / 'orders.db'}",
            "login_rate_limit_enabled": False,
        }
    )
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(
        bind=engine, expire_on_commit=False, autoflush=False
    )
    with session_factory() as session:
        seed_catalog(session)
        session.commit()
    yield session_factory
    engine.dispose()


def _create(session: Session, **overrides):
    values = {
        "title": "قانون الشغل",
        "quantity": 2,
        "unit_price_centimes": 7000,
        "phone": "0612345678",
        "source": "phone",
        "city": "الدار البيضاء",
        "note": "يتصل بعد الخامسة",
    }
    values.update(overrides)
    return orders.create_order(session, **values)


def test_orders_table_has_only_the_ledger_inventory(tmp_path: Path) -> None:
    db_path = tmp_path / "schema.db"
    _upgrade_head(db_path)
    engine = create_db_engine(f"sqlite:///{db_path}")
    try:
        inspector = inspect(engine)
        assert "orders" in inspector.get_table_names()
        columns = {column["name"]: column["type"] for column in inspector.get_columns("orders")}
        assert set(columns) == {
            "id",
            "name",
            "phone",
            "city",
            "note",
            "line_items",
            "source",
            "state",
            "total_centimes",
            "contacted_at",
            "prepared_at",
            "done_at",
            "cancelled_at",
            "cancel_reason",
            "anonymized_at",
            "created_at",
            "updated_at",
        }
        # Story 5.9: a deleted customer leaves no phone behind.
        assert next(
            column for column in inspector.get_columns("orders")
            if column["name"] == "phone"
        )["nullable"] is True
        assert isinstance(columns["total_centimes"], Integer)
        for name in columns:
            assert not any(word in name.lower() for word in PAYMENT_WORDS), name
        for column in inspector.get_columns("orders"):
            assert not isinstance(column["type"], Float)
        assert "orders" in {
            table
            for table in inspector.get_table_names()
        }
        # Phone lookups are indexed for the ledger and returning-customer path.
        indexes = {
            index["name"]: index["column_names"]
            for index in inspector.get_indexes("orders")
        }
        assert any(columns == ["phone"] for columns in indexes.values())
    finally:
        engine.dispose()


def test_quick_add_computes_the_total_and_keeps_line_items(factory) -> None:
    with factory() as session:
        order = _create(session, quantity=3, unit_price_centimes=7000)
        session.commit()

        assert order.total_centimes == 21000
        assert order.state.value == "new"
        assert order.source.value == "phone"
        assert order.line_items == [
            {
                "title": "قانون الشغل",
                "book_id": None,
                "quantity": 3,
                "unit_price_centimes": 7000,
                "line_total_centimes": 21000,
            }
        ]
        assert order.created_at is not None
        assert order.updated_at is not None


def test_free_text_title_needs_no_book_and_an_existing_book_can_be_attached(factory) -> None:
    with factory() as session:
        book = session.scalars(select(Book).order_by(Book.id)).first()
        assert book is not None

        free = _create(session, title="كتاب لم يُسجَّل بعد")
        attached = _create(session, phone="0611111111", title=book.title_ar, book_id=book.id)
        session.commit()

        assert free.line_items[0]["book_id"] is None
        assert attached.line_items[0]["book_id"] == book.id


def test_order_creation_is_attributed_in_the_change_log(factory) -> None:
    with factory() as session:
        account, _ = staff.create_staff_account(session, "chafika")
        session.commit()

        _create(session, actor_id=account.id)
        session.commit()

        rows = session.scalars(
            select(ChangeLog).where(ChangeLog.event == "order_created")
        ).all()
        assert len(rows) == 1
        assert rows[0].actor_id == account.id
        assert rows[0].payload["total_centimes"] == 14000
        assert "phone" not in rows[0].payload


def test_duplicate_phone_inside_the_window_prompts_then_can_be_confirmed(factory) -> None:
    at = datetime(2026, 11, 23, 10, 0, tzinfo=UTC)
    with factory() as session:
        first = _create(session, now=at)
        session.commit()

        with pytest.raises(orders.DuplicateOrderError) as excinfo:
            _create(session, now=at + timedelta(minutes=3))
        assert excinfo.value.existing_order_id == first.id
        assert "هل هذا الطلب موجود؟" in excinfo.value.message_ar

        confirmed = _create(
            session,
            now=at + timedelta(minutes=3),
            confirm_duplicate=True,
        )
        session.commit()
        assert len(session.scalars(select(Order)).all()) == 2
        assert confirmed.id != first.id


def test_duplicate_window_ends_and_phone_formats_are_normalized(factory) -> None:
    at = datetime(2026, 11, 23, 10, 0, tzinfo=UTC)
    with factory() as session:
        first = _create(session, phone="+212 612-345-678", now=at)
        session.commit()

        assert first.phone == "212612345678"
        with pytest.raises(orders.DuplicateOrderError):
            _create(session, phone="212612345678", now=at + timedelta(minutes=5))

        later = _create(session, phone="212612345678", now=at + timedelta(minutes=11))
        session.commit()
        assert later.id != first.id


def test_ledger_lists_today_newest_first_with_every_source(factory) -> None:
    at = datetime(2026, 11, 23, 9, 0, tzinfo=UTC)
    with factory() as session:
        web = _create(session, source="web", phone="0600000001", now=at)
        whatsapp = _create(session, source="whatsapp", phone="0600000002", now=at + timedelta(minutes=5))
        phone = _create(session, source="phone", phone="0600000003", now=at + timedelta(minutes=10))
        yesterday = _create(session, source="phone", phone="0600000004", now=at - timedelta(days=1))
        session.commit()

        rows = orders.list_orders(
            session, since=at.replace(hour=0, minute=0, second=0, microsecond=0)
        )

        assert [row.id for row in rows] == [phone.id, whatsapp.id, web.id]
        payload = orders.order_payload(rows[0])
        assert payload["source"] == "phone"
        assert payload["phone"] == "0600000003"
        assert payload["createdAt"]
        assert payload["totalCentimes"] == 14000
        assert payload["lineItems"][0]["title"] == "قانون الشغل"
        assert yesterday.id not in [row.id for row in rows]


def test_empty_ledger_is_an_honest_empty_list(factory) -> None:
    with factory() as session:
        assert orders.list_orders(session, since=datetime.now(UTC)) == []
        assert orders.order_payload_list([]) == {"items": [], "empty": True}


def test_validation_speaks_plain_arabic(factory) -> None:
    with factory() as session:
        cases = [
            ({"title": "  "}, "title"),
            ({"quantity": 0}, "quantity"),
            ({"unit_price_centimes": -1}, "unit_price_centimes"),
            ({"phone": "12"}, "phone"),
            ({"source": "email"}, "source"),
        ]
        for overrides, field in cases:
            with pytest.raises(orders.OrderError) as excinfo:
                _create(session, **overrides)
            assert excinfo.value.field == field
            assert excinfo.value.message_ar
            assert "error" not in excinfo.value.message_ar.lower()


def test_book_options_match_titles_with_the_current_price(factory) -> None:
    with factory() as session:
        book = session.scalars(
            select(Book).where(Book.title_ar.contains("قانون"))
        ).first()
        assert book is not None

        options = orders.book_options(session, book.title_ar, limit=12)

        assert options
        match = next(option for option in options if option["id"] == book.id)
        assert match["titleAr"]
        assert isinstance(match["priceCentimes"], int) or match["priceCentimes"] is None


def test_shop_day_start_uses_the_configured_timezone() -> None:
    settings = get_settings().model_copy(update={"shop_timezone": "Africa/Casablanca"})
    now = datetime(2026, 11, 23, 23, 30, tzinfo=UTC)

    start = orders.shop_day_start(settings, now=now)

    assert start.tzinfo is not None
    assert start <= now
    assert start.hour in (22, 23) or start.day in (22, 23)
