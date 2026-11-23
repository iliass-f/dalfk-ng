"""Story 5.2 — one-tap transitions, cancellation reasons and the stale flag.

The Order Card is the ledger's honesty: each tap sets the shop's own state and
a timestamp, cancellation is a distinct, reasoned record, and an order left
uncontacted for more than four working hours flags itself from configuration —
never a hardcoded clock.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.models.change_log import ChangeLog
from app.models.enums import OrderState
from app.seed import seed_catalog
from app.services import orders, staff
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def factory(tmp_path) -> Iterator[sessionmaker[Session]]:
    settings = get_settings().model_copy(
        update={
            "environment": "test",
            "database_url": f"sqlite:///{tmp_path / 'transitions.db'}",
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


def _settings(**updates: object) -> Settings:
    values = {
        "shop_timezone": "Africa/Casablanca",
        "shop_open_hour": 9,
        "shop_close_hour": 18,
        "shop_workdays": "0,1,2,3,4,5",
    }
    values.update(updates)
    return get_settings().model_copy(update=values)


def _order(session: Session, *, at: datetime | None = None):
    return orders.create_order(
        session,
        title="قانون الشغل",
        quantity=1,
        unit_price_centimes=7000,
        phone="0612345678",
        source="phone",
        now=at,
    )


def _events(session: Session) -> list[ChangeLog]:
    return list(
        session.scalars(
            select(ChangeLog)
            .where(ChangeLog.event.like("order_%"))
            .order_by(ChangeLog.id)
        ).all()
    )


def test_each_tap_sets_its_timestamp_and_logs_a_past_tense_event(factory) -> None:
    start = datetime(2026, 11, 23, 10, 0, tzinfo=UTC)
    with factory() as session:
        account, _ = staff.create_staff_account(session, "chafika")
        session.commit()
        order = _order(session, at=start)
        session.commit()

        orders.transition_order(
            session,
            order,
            "contacted",
            actor_id=account.id,
            now=start + timedelta(minutes=10),
        )
        orders.transition_order(
            session,
            order,
            "prepared",
            actor_id=account.id,
            now=start + timedelta(minutes=20),
        )
        orders.transition_order(
            session, order, "done", actor_id=account.id, now=start + timedelta(minutes=30)
        )
        session.commit()

        assert order.state == OrderState.DONE
        assert order.contacted_at is not None
        assert order.prepared_at is not None
        assert order.done_at is not None
        assert order.updated_at >= start + timedelta(minutes=30)

        events = _events(session)
        assert [event.event for event in events] == [
            "order_created",
            "order_contacted",
            "order_prepared",
            "order_completed",
        ]
        assert events[-1].actor_id == account.id
        assert events[-1].payload["from_state"] == "prepared"
        assert events[-1].payload["to_state"] == "done"


def test_tapping_the_same_state_is_a_noop(factory) -> None:
    start = datetime(2026, 11, 23, 10, 0, tzinfo=UTC)
    with factory() as session:
        order = _order(session, at=start)
        session.commit()
        orders.transition_order(session, order, "contacted", now=start + timedelta(minutes=5))
        contacted_at = order.contacted_at
        session.commit()

        orders.transition_order(
            session, order, "contacted", now=start + timedelta(minutes=50)
        )
        session.commit()

        assert order.state == OrderState.CONTACTED
        assert order.contacted_at == contacted_at
        assert [event.event for event in _events(session)] == [
            "order_created",
            "order_contacted",
        ]


def test_a_mis_tap_is_corrected_by_tapping_the_next_state(factory) -> None:
    start = datetime(2026, 11, 23, 10, 0, tzinfo=UTC)
    with factory() as session:
        order = _order(session, at=start)
        session.commit()

        orders.transition_order(session, order, "done", now=start + timedelta(minutes=1))
        orders.transition_order(
            session, order, "prepared", now=start + timedelta(minutes=2)
        )
        session.commit()

        assert order.state == OrderState.PREPARED
        assert order.done_at is not None
        assert order.prepared_at is not None


def test_cancellation_requires_a_reason_and_is_not_done(factory) -> None:
    start = datetime(2026, 11, 23, 10, 0, tzinfo=UTC)
    with factory() as session:
        order = _order(session, at=start)
        session.commit()

        with pytest.raises(orders.OrderError) as excinfo:
            orders.transition_order(session, order, "cancelled", now=start)
        assert excinfo.value.field == "reason"
        assert "سبب" in excinfo.value.message_ar

        orders.transition_order(
            session,
            order,
            "cancelled",
            reason="العميل ألغى الطلب هاتفيًا",
            now=start + timedelta(minutes=5),
        )
        session.commit()

        assert order.state == OrderState.CANCELLED
        assert order.cancel_reason == "العميل ألغى الطلب هاتفيًا"
        assert order.cancelled_at is not None
        assert order.done_at is None
        cancelled = _events(session)[-1]
        assert cancelled.event == "order_cancelled"
        assert cancelled.payload["reason"] == "العميل ألغى الطلب هاتفيًا"


def test_working_minutes_respect_shop_hours_and_workdays() -> None:
    settings = _settings()
    zone = ZoneInfo("Africa/Casablanca")

    # Monday 16:00 → Tuesday 11:00 local = 2h Monday + 2h Tuesday.
    start = datetime(2026, 11, 23, 16, 0, tzinfo=zone)
    end = datetime(2026, 11, 24, 11, 0, tzinfo=zone)
    assert orders.working_minutes_between(start, end, settings) == pytest.approx(240)

    # Sunday is closed by default (0..5 = Monday..Saturday).
    sunday_start = datetime(2026, 11, 29, 10, 0, tzinfo=zone)
    sunday_end = datetime(2026, 11, 29, 17, 0, tzinfo=zone)
    assert orders.working_minutes_between(
        sunday_start, sunday_end, settings
    ) == pytest.approx(0.0)


def test_stale_is_strictly_more_than_four_working_hours_and_new_only(factory) -> None:
    settings = _settings()
    monday_open = datetime(2026, 11, 23, 9, 0, tzinfo=UTC)
    with factory() as session:
        order = _order(session, at=monday_open)
        session.commit()

        assert (
            orders.is_stale(
                order,
                settings,
                now=monday_open + timedelta(hours=4),
            )
            is False
        )
        assert (
            orders.is_stale(
                order,
                settings,
                now=monday_open + timedelta(hours=4, minutes=1),
            )
            is True
        )

        orders.transition_order(
            session, order, "contacted", now=monday_open + timedelta(hours=1)
        )
        session.commit()
        assert (
            orders.is_stale(
                order,
                settings,
                now=monday_open + timedelta(hours=6),
            )
            is False
        )


def test_payload_carries_the_state_timestamps_and_stale_flag(factory) -> None:
    settings = _settings()
    start = datetime(2026, 11, 23, 9, 0, tzinfo=UTC)
    with factory() as session:
        order = _order(session, at=start)
        orders.transition_order(session, order, "contacted", now=start + timedelta(minutes=30))
        session.commit()

        payload = orders.order_payload(
            order, settings=settings, now=start + timedelta(hours=5)
        )

        assert payload["state"] == "contacted"
        assert payload["contactedAt"]
        assert payload["doneAt"] is None
        assert payload["cancelReason"] is None
        assert payload["isStale"] is False
