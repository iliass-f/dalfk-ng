"""Story 5.5 — the public one-screen checkout API.

`POST /api/orders` is the only unauthenticated write on the site. It trusts
nothing from the browser: every slug resolves to a published edition, every
price and total comes from the catalog, the phone must be Moroccan or GCC, and
the honeypot and the 10-orders/min/IP window stop bots without a CAPTCHA
(FR-18, DR-3).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.catalog import Edition
from app.models.change_log import ChangeLog
from app.models.enums import StockState
from app.models.jobs import Job
from app.models.order import Order
from app.seed import seed_catalog
from app.services import listing, orders
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

PAYMENT_WORDS = ("الدفع", "بطاقة", "تحويل", "pay", "card")


def _settings(tmp_path: Path, **overrides: Any) -> Settings:
    values = {
        "environment": "test",
        "database_url": f"sqlite:///{tmp_path / 'checkout.db'}",
        "media_root": tmp_path / "media",
        "internal_api_token": None,
        "login_rate_limit_enabled": False,
        "admin_freeze_file": tmp_path / "admin-frozen",
        "ntfy_base_url": "",
        "smtp_host": "",
        "smtp_from": "",
    }
    values.update(overrides)
    return get_settings().model_copy(update=values)


@pytest.fixture
def checkout_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings]]:
    settings = _settings(tmp_path)
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    with factory() as session:
        seed_catalog(session)
        session.commit()

    client = TestClient(create_app(settings), base_url="https://testserver")
    try:
        yield client, factory, settings
    finally:
        engine.dispose()


def _public_edition(factory: sessionmaker[Session], index: int = 0) -> dict[str, Any]:
    with factory() as session:
        edition = session.scalars(
            select(Edition)
            .where(
                Edition.is_published.is_(True),
                Edition.stock_state == StockState.AVAILABLE,
            )
            .order_by(Edition.id)
        ).all()[index]
        return {
            "slug": edition.slug,
            "title": edition.book.title_ar,
            "price": edition.price_centimes,
            "book_id": edition.book_id,
        }


def _body(slug: str, *, quantity: int = 2, **overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "name": "الحاج العربي",
        "phone": "0612345678",
        "city": "الدار البيضاء",
        "note": "يتصل بعد الخامسة",
        "items": [{"slug": slug, "quantity": quantity}],
        "website": "",
    }
    payload.update(overrides)
    return payload


def test_a_web_order_lands_in_the_ledger_with_the_server_total(
    checkout_app,
) -> None:
    client, factory, _ = checkout_app
    book = _public_edition(factory)

    response = client.post("/api/orders", json=_body(book["slug"], quantity=3))

    assert response.status_code == 201
    payload = response.json()
    assert payload["orderId"]
    assert payload["totalCentimes"] == book["price"] * 3
    assert payload["phone"] == "212612345678"
    assert payload["displayPhone"] == "06 12 34 56 78"
    assert payload["message"].startswith("طلبك أُرسل. سنتصل بك اليوم على الرقم")
    for word in PAYMENT_WORDS:
        assert word not in payload["message"], word

    with factory() as session:
        order = session.get(Order, payload["orderId"])
        assert order is not None
        assert order.source.value == "web"
        assert order.state.value == "new"
        assert order.total_centimes == book["price"] * 3
        assert order.name == "الحاج العربي"
        assert order.city == "الدار البيضاء"
        assert order.note == "يتصل بعد الخامسة"
        assert order.line_items[0]["title"] == book["title"]
        assert order.line_items[0]["book_id"] == book["book_id"]
        assert order.line_items[0]["quantity"] == 3

        log = session.scalars(
            select(ChangeLog).where(ChangeLog.event == "order_created")
        ).all()
        assert len(log) == 1
        assert log[0].actor_id is None
        assert log[0].payload["source"] == "web"
        assert "phone" not in log[0].payload


def test_the_server_ignores_client_prices_and_totals(checkout_app) -> None:
    client, factory, _ = checkout_app
    book = _public_edition(factory)

    body = _body(book["slug"], quantity=2)
    body["items"][0]["unit_price_centimes"] = 1
    body["total_centimes"] = 1

    response = client.post("/api/orders", json=body)

    assert response.status_code == 201
    assert response.json()["totalCentimes"] == book["price"] * 2


def test_multiple_lines_are_priced_individually_and_summed(checkout_app) -> None:
    client, factory, _ = checkout_app
    first = _public_edition(factory, 0)
    second = _public_edition(factory, 1)

    response = client.post(
        "/api/orders",
        json=_body(
            first["slug"],
            quantity=1,
            items=[
                {"slug": first["slug"], "quantity": 1},
                {"slug": second["slug"], "quantity": 3},
            ],
        ),
    )

    assert response.status_code == 201
    assert response.json()["totalCentimes"] == first["price"] + second["price"] * 3
    with factory() as session:
        order = session.get(Order, response.json()["orderId"])
        assert len(order.line_items) == 2


def test_duplicate_lines_merge_into_one_quantity(checkout_app) -> None:
    client, factory, _ = checkout_app
    book = _public_edition(factory)

    response = client.post(
        "/api/orders",
        json=_body(
            book["slug"],
            items=[
                {"slug": book["slug"], "quantity": 2},
                {"slug": book["slug"], "quantity": 1},
            ],
        ),
    )

    assert response.status_code == 201
    with factory() as session:
        order = session.get(Order, response.json()["orderId"])
    assert len(order.line_items) == 1
    assert order.line_items[0]["quantity"] == 3
    assert order.total_centimes == book["price"] * 3


def test_an_unknown_book_is_refused_with_an_arabic_message(checkout_app) -> None:
    client, factory, _ = checkout_app

    response = client.post("/api/orders", json=_body("not-a-book"))

    assert response.status_code == 400
    detail = response.json()
    assert detail["code"] == "book_unavailable"
    assert detail["fields"]["items"]
    assert "الكتب" in detail["fields"]["items"]
    with factory() as session:
        assert session.scalars(select(Order)).all() == []


@pytest.mark.parametrize(
    ("phone", "normalized", "display"),
    [
        ("0612345678", "212612345678", "06 12 34 56 78"),
        ("+212 612 345 678", "212612345678", "06 12 34 56 78"),
        ("00212612345678", "212612345678", "06 12 34 56 78"),
        ("0712345678", "212712345678", "07 12 34 56 78"),
        ("0522123456", "212522123456", "05 22 12 34 56"),
        ("+966 50 123 4567", "966501234567", "+966 50 123 4567"),
        ("00966501234567", "966501234567", "+966 50 123 4567"),
        ("+971 50 123 4567", "971501234567", "+971 50 123 4567"),
        ("+974 3312 3456", "97433123456", "+974 3312 3456"),
        ("+965 5012 3456", "96550123456", "+965 5012 3456"),
        ("+973 3612 3456", "97336123456", "+973 3612 3456"),
        ("+968 9123 4567", "96891234567", "+968 9123 4567"),
    ],
)
def test_moroccan_and_gcc_numbers_are_accepted(
    checkout_app, phone: str, normalized: str, display: str
) -> None:
    client, factory, _ = checkout_app
    book = _public_edition(factory)

    response = client.post("/api/orders", json=_body(book["slug"], phone=phone))

    assert response.status_code == 201, response.text
    assert response.json()["phone"] == normalized
    assert response.json()["displayPhone"] == display


@pytest.mark.parametrize(
    "phone",
    [
        "123456",
        "0612345",
        "+33 6 12 34 56 78",
        "061234567890123",
        "+212 412 345 678",
        "+974 12345678",
        "+965 12345678",
        "+973 12345678",
        "+968 12345678",
        "+966 123456789",
    ],
)
def test_foreign_or_malformed_numbers_are_refused_in_arabic(
    checkout_app, phone: str
) -> None:
    client, factory, _ = checkout_app
    book = _public_edition(factory)

    response = client.post("/api/orders", json=_body(book["slug"], phone=phone))

    assert response.status_code == 400
    detail = response.json()
    assert detail["code"] == "invalid_phone"
    message = detail["fields"]["phone"]
    assert "مغربي" in message and "خليجي" in message
    with factory() as session:
        assert session.scalars(select(Order)).all() == []


@pytest.mark.parametrize(
    ("override", "field"),
    [
        ({"name": "  "}, "name"),
        ({"city": ""}, "city"),
        ({"name": "أ" * 200}, "name"),
        ({"note": "ن" * 3000}, "note"),
    ],
)
def test_customer_fields_are_validated_with_field_level_copy(
    checkout_app, override: dict[str, Any], field: str
) -> None:
    client, factory, _ = checkout_app
    book = _public_edition(factory)

    response = client.post(
        "/api/orders", json=_body(book["slug"], **override)
    )

    assert response.status_code == 400
    assert response.json()["fields"][field]
    assert "error" not in response.json()["fields"][field].lower()


@pytest.mark.parametrize(
    "items",
    [
        [],
        [{"slug": "any", "quantity": 0}],
        [{"slug": "any", "quantity": 500}],
        [{"slug": "", "quantity": 1}],
    ],
)
def test_the_cart_lines_are_validated(checkout_app, items: list[dict[str, Any]]) -> None:
    client, factory, _ = checkout_app
    book = _public_edition(factory)
    body = _body(book["slug"], items=items)

    response = client.post("/api/orders", json=body)

    assert response.status_code == 400
    assert response.json()["fields"]["items"]


def test_the_honeypot_is_silently_discarded(checkout_app) -> None:
    client, factory, _ = checkout_app
    book = _public_edition(factory)

    response = client.post(
        "/api/orders",
        json=_body(book["slug"], website="https://spam.example"),
    )

    assert response.status_code == 201
    assert response.json() == {"status": "discarded"}
    with factory() as session:
        assert session.scalars(select(Order)).all() == []
        assert (
            session.scalars(
                select(ChangeLog).where(ChangeLog.event == "order_created")
            ).all()
            == []
        )


def test_ten_orders_a_minute_per_ip_then_a_graceful_throttle(checkout_app) -> None:
    client, factory, _ = checkout_app
    book = _public_edition(factory)

    for _ in range(10):
        assert client.post("/api/orders", json=_body(book["slug"])).status_code == 201

    throttled = client.post("/api/orders", json=_body(book["slug"]))

    assert throttled.status_code == 429
    assert throttled.headers["Retry-After"]
    assert "طلبات" in throttled.json()["detail"]
    assert throttled.json()["code"] == "order_rate_limited"


def test_a_placed_web_order_fires_the_parrot(tmp_path: Path) -> None:
    """The public path is the same service hook: both legs queue atomically."""
    settings = _settings(
        tmp_path,
        ntfy_base_url="http://ntfy.test:80",
        ntfy_orders_user="orders",
        ntfy_orders_password="s3cret",
        smtp_host="smtp.example.test",
        smtp_from="boutique@example.test",
    )
    engine = create_db_engine(f"sqlite:///{tmp_path / 'parrot-web.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    with factory() as session:
        seed_catalog(session)
        session.commit()
        book = session.scalars(
            select(Edition)
            .where(
                Edition.is_published.is_(True),
                Edition.stock_state == StockState.AVAILABLE,
            )
            .order_by(Edition.id)
        ).first()
        assert book is not None
        order = orders.create_web_order(
            session,
            name="الحاج العربي",
            phone="0612345678",
            city="الرباط",
            note=None,
            lines=[{"slug": book.slug, "quantity": 1}],
            settings=settings,
        )
        session.commit()

        kinds = [job.kind for job in session.scalars(select(Job).order_by(Job.id))]
        assert kinds == ["push", "email"]
        assert order.source.value == "web"
    engine.dispose()


def test_checkout_is_prerendered_but_never_in_the_sitemap(tmp_path: Path) -> None:
    engine = create_db_engine(f"sqlite:///{tmp_path / 'sitemap.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    with factory() as session:
        seed_catalog(session)
        session.commit()
        payload = listing.sitemap_paths(session, with_views=True)

    assert "/checkout" in payload["prerender"]
    assert "/checkout" not in payload["paths"]
    assert "/checkout" not in payload["paths"]
    engine.dispose()


def test_the_r2_launch_checklist_makes_cndp_a_hard_gate() -> None:
    checklist = (
        Path(__file__).resolve().parents[2]
        / "docs"
        / "runbooks"
        / "r2-launch-checklist.md"
    ).read_text(encoding="utf-8")

    for token in ("CNDP", "prior declaration", "checkout", "10", "60", "a11y", "R2"):
        assert token in checklist, token
    assert "before the flip" in checklist.lower()
