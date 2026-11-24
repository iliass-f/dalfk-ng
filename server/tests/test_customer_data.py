"""Story 5.9 — minimal, deletable, anonymized customer data (NFR-17).

One staff action removes every personal identifier from the live row; the
scheduled job reduces completed orders older than 24 months to anonymous sales
statistics; access and rectification ride the same card. The order history row
and the totals survive; the identity does not.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.change_log import ChangeLog
from app.models.order import Order
from app.routers import auth as auth_router
from app.services import customer_data, orders, staff
from app.services.media.scheduler import create_scheduler
from fastapi.testclient import TestClient
from pyotp.totp import TOTP
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

BASE_TIME = datetime(2026, 11, 23, 9, 0, tzinfo=UTC)


def _settings(tmp_path: Path, **overrides) -> Settings:
    values = {
        "environment": "test",
        "database_url": f"sqlite:///{tmp_path / 'privacy.db'}",
        "login_rate_limit_enabled": False,
    }
    values.update(overrides)
    return get_settings().model_copy(update=values)


@pytest.fixture
def factory(tmp_path: Path) -> Iterator[tuple[sessionmaker[Session], Settings]]:
    settings = _settings(tmp_path)
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(
        bind=engine, expire_on_commit=False, autoflush=False
    )
    try:
        yield session_factory, settings
    finally:
        engine.dispose()


def _order(
    session: Session,
    settings: Settings,
    *,
    when: datetime = BASE_TIME,
    phone: str = "0612345678",
    state: str = "new",
    title: str = "قانون الشغل",
) -> Order:
    order = orders.create_order(
        session,
        title=title,
        quantity=2,
        unit_price_centimes=7000,
        phone=phone,
        source="phone",
        city="الدار البيضاء",
        note="يتصل بعد الخامسة",
        name="الحاج العربي",
        actor_id=None,
        confirm_duplicate=True,
        settings=settings,
        now=when,
    )
    if state in {"done", "cancelled"}:
        orders.transition_order(
            session,
            order,
            state,
            reason="الطلب اكتمل" if state == "cancelled" else None,
            now=when + timedelta(hours=2),
        )
    session.flush()
    return order


def test_a_deletion_request_removes_every_identifier_from_the_live_row(
    factory,
) -> None:
    factory_, settings = factory
    with factory_() as session:
        account, _ = staff.create_staff_account(session, "chafika")
        order = _order(session, settings)
        session.commit()
        order_id = order.id
        total = order.total_centimes
        line_items = list(order.line_items)

        removed = customer_data.delete_customer_data(
            session, order, actor_id=account.id
        )
        session.commit()

        assert removed is True
        row = session.get(Order, order_id)
        session.refresh(row)
        # Verified by database inspection: name, phone, city and note are gone.
        assert row.name is None
        assert row.phone is None
        assert row.city is None
        assert row.note is None
        assert row.anonymized_at is not None
        # The sale survives as anonymous statistics.
        assert row.total_centimes == total
        assert row.line_items == line_items
        assert row.state.value == "new"

        log = session.scalars(
            select(ChangeLog).where(ChangeLog.event == "customer_data_deleted")
        ).all()
        assert len(log) == 1
        assert log[0].actor_id == account.id
        assert log[0].payload == {"order_id": order_id, "reason": "request"}
        assert "phone" not in log[0].payload

        # Deleting twice is a no-op: no second history row.
        assert (
            customer_data.delete_customer_data(session, row, actor_id=account.id)
            is False
        )
        session.commit()
        assert (
            len(
                session.scalars(
                    select(ChangeLog).where(
                        ChangeLog.event == "customer_data_deleted"
                    )
                ).all()
            )
            == 1
        )


def test_the_scheduled_job_reduces_completed_orders_older_than_24_months(
    factory,
) -> None:
    factory_, settings = factory
    now = BASE_TIME + timedelta(days=365 * 4)
    with factory_() as session:
        old_done = _order(
            session,
            settings,
            when=now - timedelta(days=365 * 3),
            phone="0600000001",
            state="done",
        )
        old_cancelled = _order(
            session,
            settings,
            when=now - timedelta(days=365 * 3),
            phone="0600000002",
            state="cancelled",
        )
        recent_done = _order(
            session,
            settings,
            when=now - timedelta(days=365 * 1),
            phone="0600000003",
            state="done",
        )
        old_open = _order(
            session,
            settings,
            when=now - timedelta(days=365 * 3),
            phone="0600000004",
            state="new",
        )
        session.commit()

        count = customer_data.anonymize_expired_orders(
            session, settings, now=now
        )
        session.commit()

        assert count == 2
        for identifier in (old_done.id, old_cancelled.id):
            row = session.get(Order, identifier)
            session.refresh(row)
            assert row.phone is None
            assert row.name is None
            assert row.city is None
            assert row.note is None
            assert row.anonymized_at is not None
        for identifier in (recent_done.id, old_open.id):
            row = session.get(Order, identifier)
            session.refresh(row)
            assert row.phone is not None
            assert row.name is not None
            assert row.anonymized_at is None

        events = session.scalars(
            select(ChangeLog).where(ChangeLog.event == "order_anonymized")
        ).all()
        assert len(events) == 2
        assert {event.payload["reason"] for event in events} == {"retention"}

        # A second run is idempotent.
        assert customer_data.anonymize_expired_orders(session, settings, now=now) == 0


def test_rectification_updates_only_the_customer_fields_and_is_attributed(
    factory,
) -> None:
    factory_, settings = factory
    with factory_() as session:
        account, _ = staff.create_staff_account(session, "chafika")
        order = _order(session, settings)
        session.commit()
        total = order.total_centimes
        line_items = list(order.line_items)

        customer_data.correct_customer_data(
            session,
            order,
            name="فاطمة الزهراء",
            phone="+212 612 000 111",
            city="الرباط",
            note="تتصل صباحًا",
            actor_id=account.id,
        )
        session.commit()

        assert order.name == "فاطمة الزهراء"
        assert order.phone == "212612000111"
        assert order.city == "الرباط"
        assert order.note == "تتصل صباحًا"
        assert order.total_centimes == total
        assert order.line_items == line_items

        log = session.scalars(
            select(ChangeLog).where(ChangeLog.event == "customer_data_corrected")
        ).all()
        assert len(log) == 1
        assert log[0].actor_id == account.id
        assert log[0].payload == {"order_id": order.id}


def test_rectification_refuses_an_unreachable_phone_with_arabic_copy(
    factory,
) -> None:
    factory_, settings = factory
    with factory_() as session:
        order = _order(session, settings)
        session.commit()

        with pytest.raises(orders.OrderError) as excinfo:
            customer_data.correct_customer_data(
                session,
                order,
                name="الاسم",
                phone="12345",
                city="الرباط",
                note=None,
            )
        assert excinfo.value.field == "phone"
        assert "مغربي" in excinfo.value.message_ar
        assert order.phone == "0612345678"


def test_rectifying_an_anonymized_order_brings_the_identity_back(factory) -> None:
    factory_, settings = factory
    with factory_() as session:
        order = _order(session, settings)
        session.commit()
        customer_data.delete_customer_data(session, order)
        session.commit()

        customer_data.correct_customer_data(
            session,
            order,
            name="عميل جديد",
            phone="0612345678",
            city="فاس",
            note=None,
        )
        session.commit()

        assert order.phone == "212612345678"
        assert order.name == "عميل جديد"
        assert order.anonymized_at is None


def test_the_retention_schedule_is_a_daily_scheduler_job(factory) -> None:
    _, settings = factory
    scheduler = create_scheduler(settings)

    job = scheduler.get_job(customer_data.ANONYMIZATION_JOB_ID)
    assert job is not None
    assert job.trigger.timezone.key == "Africa/Casablanca"

    disabled = settings.model_copy(update={"order_anonymization_enabled": False})
    scheduler = create_scheduler(disabled)
    assert scheduler.get_job(customer_data.ANONYMIZATION_JOB_ID) is None


def test_the_lifecycle_runbook_documents_the_schedule_and_backups() -> None:
    runbook = (
        Path(__file__).resolve().parents[2]
        / "docs"
        / "runbooks"
        / "customer-data-lifecycle.md"
    ).read_text(encoding="utf-8")

    haystack = runbook.lower()
    for token in (
        "24 شهرًا",
        "24 months",
        "7",
        "30",
        "NFR-17",
        "DR-3",
        "OneDrive",
        "النسخ الاحتياطية",
        "backup",
        "anonymiz",
        "rectification",
        "access",
        "03:15",
    ):
        assert token.lower() in haystack, token
    assert "one action" in runbook.lower()


@pytest.fixture
def admin_app(
    tmp_path: Path,
) -> Iterator[tuple[object, sessionmaker[Session], int, Settings]]:
    settings = _settings(
        tmp_path, admin_freeze_file=tmp_path / "admin-frozen"
    )
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(
        bind=engine, expire_on_commit=False, autoflush=False
    )
    with factory() as session:
        account, _ = staff.create_staff_account(session, "chafika")
        secret = account.totp_secret or ""
        order = _order(session, settings)
        session.commit()
        order_id = order.id

    auth_router.limiter.reset()
    client = TestClient(create_app(settings), base_url="https://testserver")
    login = client.post(
        "/api/auth/login",
        json={"account_name": "chafika", "code": TOTP(secret).now()},
    )
    assert login.status_code == 200
    try:
        yield client, factory, order_id, settings
    finally:
        engine.dispose()


def test_the_redact_endpoint_serves_the_one_action_deletion(admin_app) -> None:
    client, factory, order_id, _ = admin_app

    response = client.post(f"/api/admin/orders/{order_id}/redact")

    assert response.status_code == 200
    payload = response.json()
    assert payload["phone"] is None
    assert payload["name"] is None
    assert payload["city"] is None
    assert payload["note"] is None
    assert payload["anonymizedAt"]
    with factory() as session:
        row = session.get(Order, order_id)
        session.refresh(row)
        assert row.phone is None and row.name is None


def test_the_redact_and_correct_endpoints_require_a_session_and_handle_404(
    admin_app,
) -> None:
    settings = get_settings().model_copy(
        update={"environment": "test", "database_url": "sqlite://"}
    )
    anonymous = TestClient(create_app(settings), base_url="https://testserver")
    assert anonymous.post("/api/admin/orders/1/redact").status_code == 401
    assert (
        anonymous.patch(
            "/api/admin/orders/1/customer", json={"phone": "0612345678"}
        ).status_code
        == 401
    )

    client, _, _, _ = admin_app
    missing = client.post("/api/admin/orders/99999/redact")
    assert missing.status_code == 404
    assert "الطلب غير موجود" in missing.json()["detail"]


def test_rectification_over_the_api_validates_and_returns_the_payload(
    admin_app,
) -> None:
    client, factory, order_id, _ = admin_app

    bad = client.patch(
        f"/api/admin/orders/{order_id}/customer",
        json={"name": "فاطمة", "phone": "12345", "city": "الرباط", "note": None},
    )
    assert bad.status_code == 400
    assert bad.json()["fields"]["phone"]

    good = client.patch(
        f"/api/admin/orders/{order_id}/customer",
        json={
            "name": "فاطمة الزهراء",
            "phone": "+212 612 000 111",
            "city": "الرباط",
            "note": "تتصل صباحًا",
        },
    )

    assert good.status_code == 200
    payload = good.json()
    assert payload["name"] == "فاطمة الزهراء"
    assert payload["phone"] == "212612000111"
    assert payload["city"] == "الرباط"
    with factory() as session:
        row = session.get(Order, order_id)
        session.refresh(row)
        assert row.phone == "212612000111"


def test_the_customer_data_routes_respect_the_cutover_freeze(admin_app) -> None:
    client, _, order_id, settings = admin_app
    settings.admin_freeze_file.write_text("frozen", encoding="utf-8")
    try:
        redact = client.post(f"/api/admin/orders/{order_id}/redact")
        correct = client.patch(
            f"/api/admin/orders/{order_id}/customer",
            json={"name": "اسم", "phone": "0612345678"},
        )
    finally:
        settings.admin_freeze_file.unlink(missing_ok=True)

    assert redact.status_code == 423
    assert correct.status_code == 423
