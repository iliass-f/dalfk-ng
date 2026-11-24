"""Story 5.1 — the admin Order Ledger API.

Session-gated reads and the quick-add write: one row, server-computed total,
duplicate prompt before a second order, and the today-only list that shows every
source with its timestamp and customer phone.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.order import Order
from app.routers import auth as auth_router
from app.seed import seed_catalog
from app.services import orders as orders_service
from app.services import staff
from fastapi.testclient import TestClient
from pyotp.totp import TOTP
from sqlalchemy.orm import Session, sessionmaker

BODY: dict[str, Any] = {
    "title": "قانون الشغل",
    "quantity": 2,
    "unit_price_centimes": 7000,
    "phone": "0612345678",
    "city": "الدار البيضاء",
    "note": "يتصل بعد الخامسة",
    "source": "phone",
}


def _settings(tmp_path: Path) -> Settings:
    return get_settings().model_copy(
        update={
            "environment": "test",
            "database_url": f"sqlite:///{tmp_path / 'orders-api.db'}",
            "media_root": tmp_path / "media",
            "internal_api_token": None,
            "login_rate_limit_enabled": False,
            "admin_freeze_file": tmp_path / "admin-frozen",
        }
    )


@pytest.fixture
def ledger_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings]]:
    settings = _settings(tmp_path)
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    with factory() as session:
        seed_catalog(session)
        session.commit()

    auth_router.limiter.reset()
    client = TestClient(create_app(settings), base_url="https://testserver")
    yield client, factory, settings
    engine.dispose()


def _sign_in(client: TestClient, factory: sessionmaker[Session]) -> None:
    with factory() as session:
        account, _ = staff.create_staff_account(session, "chafika")
        secret = account.totp_secret or ""
        session.commit()

    response = client.post(
        "/api/auth/login",
        json={"account_name": "chafika", "code": TOTP(secret).now()},
    )
    assert response.status_code == 200


def test_ledger_and_quick_add_require_a_session(ledger_app) -> None:
    client, _, _ = ledger_app

    assert client.get("/api/admin/orders").status_code == 401
    assert client.post("/api/admin/orders/quick-add", json=BODY).status_code == 401
    assert client.get("/api/admin/orders/book-options", params={"q": "قانون"}).status_code == 401


def test_quick_add_creates_one_order_with_the_server_total(ledger_app) -> None:
    client, factory, _ = ledger_app
    _sign_in(client, factory)

    response = client.post("/api/admin/orders/quick-add", json=BODY)

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "قانون الشغل"
    assert body["source"] == "phone"
    assert body["state"] == "new"
    assert body["totalCentimes"] == 14000
    assert body["phone"] == "0612345678"
    assert body["lineItems"][0]["lineTotalCentimes"] == 14000
    assert body["createdAt"]


def test_quick_add_lists_the_empty_ledger_honestly(ledger_app) -> None:
    client, factory, _ = ledger_app
    _sign_in(client, factory)

    body = client.get("/api/admin/orders").json()

    assert body == {"items": [], "empty": True}


def test_duplicate_phone_prompts_before_creating_and_confirmation_wins(ledger_app) -> None:
    client, factory, _ = ledger_app
    _sign_in(client, factory)
    assert client.post("/api/admin/orders/quick-add", json=BODY).status_code == 201

    duplicate = client.post("/api/admin/orders/quick-add", json=BODY)

    assert duplicate.status_code == 409
    detail = duplicate.json()
    assert detail["code"] == "duplicate_order"
    assert "هل هذا الطلب موجود؟" in detail["detail"]
    assert detail["duplicateOrder"]["phone"] == "0612345678"

    confirmed = client.post(
        "/api/admin/orders/quick-add",
        json={**BODY, "confirm_duplicate": True},
    )
    assert confirmed.status_code == 201
    assert len(client.get("/api/admin/orders").json()["items"]) == 2


def test_quick_add_accepts_free_text_and_whatsapp_source(ledger_app) -> None:
    client, factory, _ = ledger_app
    _sign_in(client, factory)

    response = client.post(
        "/api/admin/orders/quick-add",
        json={
            **BODY,
            "title": "كتاب لم يُسجَّل بعد",
            "source": "whatsapp",
            "phone": "0611111111",
        },
    )

    assert response.status_code == 201
    assert response.json()["source"] == "whatsapp"
    assert response.json()["lineItems"][0]["bookId"] is None


def test_ledger_shows_all_three_sources_with_timestamps(ledger_app) -> None:
    client, factory, settings = ledger_app
    _sign_in(client, factory)
    # Anchor safely inside the shop's day: the ledger is today-only, and a run
    # in the first minutes after local midnight must not age the older rows out.
    now = max(
        datetime.now(UTC),
        orders_service.shop_day_start(settings) + timedelta(minutes=5),
    )
    with factory() as session:
        for index, source in enumerate(("web", "whatsapp", "phone")):
            session.add(
                Order(
                    name=None,
                    phone=f"06000000{index:02d}",
                    city="الرباط",
                    note=None,
                    line_items=[
                        {
                            "title": f"طلب {source}",
                            "book_id": None,
                            "quantity": 1,
                            "unit_price_centimes": 5000,
                            "line_total_centimes": 5000,
                        }
                    ],
                    source=source,
                    state="new",
                    total_centimes=5000,
                    created_at=now - timedelta(minutes=index),
                    updated_at=now - timedelta(minutes=index),
                )
            )
        session.commit()

    items = client.get("/api/admin/orders").json()["items"]

    assert [item["source"] for item in items] == ["web", "whatsapp", "phone"]
    for item in items:
        assert item["phone"].startswith("06000000")
        assert item["createdAt"]
        assert item["totalCentimes"] == 5000


def test_quick_add_validation_returns_arabic_field_errors(ledger_app) -> None:
    client, factory, _ = ledger_app
    _sign_in(client, factory)

    response = client.post(
        "/api/admin/orders/quick-add",
        json={**BODY, "phone": "12"},
    )

    assert response.status_code == 400
    body = response.json()
    assert body["code"]
    assert "رقم" in body["detail"]
    assert body["fields"]["phone"]


def test_book_options_suggest_existing_titles_with_a_price(ledger_app) -> None:
    client, factory, _ = ledger_app
    _sign_in(client, factory)

    response = client.get("/api/admin/orders/book-options", params={"q": "قانون"})

    assert response.status_code == 200
    items = response.json()["items"]
    assert items
    assert "قانون" in items[0]["titleAr"]
    assert "priceCentimes" in items[0]
    assert "id" in items[0]


def test_one_action_freezes_and_unfreezes_the_ledger_write(ledger_app) -> None:
    client, factory, settings = ledger_app
    _sign_in(client, factory)
    settings.admin_freeze_file.parent.mkdir(parents=True, exist_ok=True)
    settings.admin_freeze_file.write_text("frozen", encoding="utf-8")

    frozen = client.post("/api/admin/orders/quick-add", json=BODY)
    assert frozen.status_code == 423

    settings.admin_freeze_file.unlink()
    assert client.post("/api/admin/orders/quick-add", json=BODY).status_code == 201


def test_state_transitions_are_one_tap_with_a_timestamp(ledger_app) -> None:
    client, factory, _ = ledger_app
    _sign_in(client, factory)
    created = client.post("/api/admin/orders/quick-add", json=BODY).json()

    response = client.post(
        f"/api/admin/orders/{created['id']}/transitions",
        json={"state": "contacted"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "contacted"
    assert body["contactedAt"]
    assert body["doneAt"] is None


def test_cancellation_requires_a_reason_and_records_it(ledger_app) -> None:
    client, factory, _ = ledger_app
    _sign_in(client, factory)
    created = client.post("/api/admin/orders/quick-add", json=BODY).json()

    refused = client.post(
        f"/api/admin/orders/{created['id']}/transitions",
        json={"state": "cancelled"},
    )
    assert refused.status_code == 400
    assert refused.json()["fields"]["reason"]

    cancelled = client.post(
        f"/api/admin/orders/{created['id']}/transitions",
        json={"state": "cancelled", "reason": "العميل ألغى الطلب"},
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["state"] == "cancelled"
    assert cancelled.json()["cancelReason"] == "العميل ألغى الطلب"
    assert cancelled.json()["cancelledAt"]


def test_transition_on_a_missing_order_is_arabic_404(ledger_app) -> None:
    client, factory, _ = ledger_app
    _sign_in(client, factory)

    response = client.post(
        "/api/admin/orders/9999/transitions", json={"state": "contacted"}
    )

    assert response.status_code == 404
    assert "الطلب" in response.json()["detail"]


def test_transition_requires_a_session(ledger_app) -> None:
    client, _, _ = ledger_app

    assert (
        client.post("/api/admin/orders/1/transitions", json={"state": "done"}).status_code
        == 401
    )


def test_ledger_rows_carry_the_stale_flag_for_staff(ledger_app) -> None:
    client, factory, _ = ledger_app
    _sign_in(client, factory)
    client.post("/api/admin/orders/quick-add", json=BODY)

    item = client.get("/api/admin/orders").json()["items"][0]

    assert item["isStale"] is False
    assert "contactedAt" in item
    assert "cancelReason" in item


def test_the_ledger_wire_carries_the_returning_customer_history(ledger_app) -> None:
    """Story 5.6 — the card's history rides the day's list, not a second call."""
    client, factory, _ = ledger_app
    _sign_in(client, factory)

    first = client.post("/api/admin/orders/quick-add", json=BODY)
    assert first.status_code == 201
    second = client.post(
        "/api/admin/orders/quick-add",
        json={**BODY, "confirm_duplicate": True},
    )
    assert second.status_code == 201

    items = client.get("/api/admin/orders").json()["items"]
    by_id = {item["id"]: item for item in items}
    newest = by_id[max(by_id)]
    oldest = by_id[min(by_id)]

    assert newest["customerOrderCount"] == 2
    assert [entry["id"] for entry in newest["customerHistory"]] == [oldest["id"]]
    assert newest["customerHistory"][0]["state"] == "new"
    assert newest["customerHistory"][0]["totalCentimes"] == 14000
    assert oldest["customerOrderCount"] == 2
    # The card's own identity is never duplicated into history.
    assert all(
        entry["id"] != newest["id"] for entry in newest["customerHistory"]
    )


def test_a_single_order_can_be_read_for_its_packing_slip(ledger_app) -> None:
    """Story 5.7 — the slip route needs the order whether or not it is today's."""
    client, factory, _ = ledger_app
    _sign_in(client, factory)
    created = client.post("/api/admin/orders/quick-add", json=BODY).json()

    response = client.get(f"/api/admin/orders/{created['id']}")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == created["id"]
    for key in (
        "name",
        "phone",
        "city",
        "note",
        "lineItems",
        "totalCentimes",
        "state",
        "source",
        "createdAt",
    ):
        assert key in body, key
    assert body["lineItems"][0]["title"] == "قانون الشغل"
    assert body["lineItems"][0]["quantity"] == 2
    assert body["lineItems"][0]["lineTotalCentimes"] == 14000
    assert body["totalCentimes"] == 14000


def test_the_slip_read_requires_a_session_and_answers_an_arabic_404(
    ledger_app,
) -> None:
    client, factory, _ = ledger_app

    assert client.get("/api/admin/orders/1").status_code == 401

    _sign_in(client, factory)
    missing = client.get("/api/admin/orders/99999")

    assert missing.status_code == 404
    assert "الطلب غير موجود" in missing.json()["detail"]


def test_the_r2_checklist_records_the_shop_printer_verification() -> None:
    checklist = (
        Path(__file__).resolve().parents[2]
        / "docs"
        / "runbooks"
        / "r2-launch-checklist.md"
    ).read_text(encoding="utf-8")

    assert "FR-24" in checklist
    assert "packing slip" in checklist.lower()
    assert "printer" in checklist.lower()
    assert "mixed-quantity" in checklist.lower()
