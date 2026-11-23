"""Story 2.3 — the book/edition editor API: atomic saves, truth, attribution."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.catalog import Book, Edition
from app.models.change_log import ChangeLog
from app.models.enums import StockState
from app.routers import auth as auth_router
from app.seed import seed_catalog
from app.services import catalog, staff
from fastapi.testclient import TestClient
from pyotp.totp import TOTP
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker


def _settings(url: str) -> Settings:
    return get_settings().model_copy(
        update={
            "database_url": url,
            "internal_api_token": None,
            "login_rate_limit_enabled": False,
        }
    )


@pytest.fixture
def editor_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session]]]:
    url = f"sqlite:///{tmp_path / 'editor.db'}"
    engine = create_db_engine(url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)

    session = factory()
    try:
        seed_catalog(session)
        session.commit()
    finally:
        session.close()

    auth_router.limiter.reset()
    client = TestClient(create_app(_settings(url)), base_url="https://testserver")
    yield client, factory
    engine.dispose()


def _sign_in(client: TestClient, factory: sessionmaker[Session]) -> int:
    session = factory()
    try:
        account, _ = staff.create_staff_account(session, "mohcine")
        secret = account.totp_secret or ""
        account_id = account.id
        session.commit()
    finally:
        session.close()
    response = client.post(
        "/api/auth/login",
        json={"account_name": "mohcine", "code": TOTP(secret).now()},
    )
    assert response.status_code == 200
    return account_id


def _first_book_id(factory: sessionmaker[Session]) -> int:
    session = factory()
    try:
        book_id = session.scalar(select(Book.id).order_by(Book.id.asc()))
        assert book_id is not None
        return int(book_id)
    finally:
        session.close()


def _body_from_detail(detail: dict) -> dict:
    edition = detail["edition"]
    return {
        "title_ar": detail["titleAr"],
        "title_fr": detail["titleFr"],
        "description": detail["description"],
        "category_id": detail["categoryId"],
        "author_ids": [author["id"] for author in detail["authors"]],
        "attribution_kind": detail["attributionKind"],
        "attribution_name": detail["attributionName"],
        "legal_role": detail["legalRole"],
        "edition": {
            "edition_number": edition["editionNumber"],
            "price_centimes": edition["priceCentimes"],
            "print_date": edition["printDate"],
            "stock_state": edition["stockState"],
            "isbn": edition["isbn"],
            "page_count": edition["pageCount"],
            "width_mm": edition["widthMm"],
            "height_mm": edition["heightMm"],
        },
    }


def test_editor_endpoints_require_a_session(editor_app) -> None:
    client, factory = editor_app
    book_id = _first_book_id(factory)
    assert client.get(f"/api/admin/books/{book_id}").status_code == 401
    assert client.get("/api/admin/options").status_code == 401
    assert client.put(f"/api/admin/books/{book_id}", json={}).status_code == 401


def test_save_updates_book_and_edition_atomically_with_attribution(editor_app) -> None:
    client, factory = editor_app
    account_id = _sign_in(client, factory)
    book_id = _first_book_id(factory)

    detail = client.get(f"/api/admin/books/{book_id}").json()
    body = _body_from_detail(detail)
    body["title_ar"] = "القانون المدني — طبعة منقّحة"
    body["title_fr"] = "Code civil — édition revue"
    body["edition"]["price_centimes"] = 13500
    body["edition"]["stock_state"] = "on_order"
    body["edition"]["page_count"] = 640

    response = client.put(f"/api/admin/books/{book_id}", json=body)
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["titleAr"] == "القانون المدني — طبعة منقّحة"
    assert payload["edition"]["priceCentimes"] == 13500
    assert payload["edition"]["stockState"] == "on_order"
    assert payload["edition"]["pageCount"] == 640

    session = factory()
    try:
        book = session.get(Book, book_id)
        assert book is not None
        edition = session.scalar(
            select(Edition).where(Edition.book_id == book_id, Edition.is_current.is_(True))
        )
        assert edition is not None
        assert edition.price_centimes == 13500
        assert edition.page_count == 640
        assert str(edition.stock_state) in {
            "StockState.ON_ORDER",
            "on_order",
        }

        events = session.scalars(
            select(ChangeLog).where(ChangeLog.book_id == book_id)
        ).all()
        by_event = {row.event: row for row in events}
        assert {"book_updated", "edition_updated", "stock_changed"} <= set(by_event)
        for event in ("book_updated", "edition_updated", "stock_changed"):
            assert by_event[event].actor_id == account_id
    finally:
        session.close()


def test_invalid_save_returns_a_field_error_and_rolls_everything_back(
    editor_app,
) -> None:
    client, factory = editor_app
    _sign_in(client, factory)
    book_id = _first_book_id(factory)
    detail = client.get(f"/api/admin/books/{book_id}").json()
    body = _body_from_detail(detail)
    body["title_ar"] = "   "
    body["edition"]["price_centimes"] = 99900

    session = factory()
    try:
        log_count = int(session.scalar(select(func.count(ChangeLog.id))) or 0)
    finally:
        session.close()

    response = client.put(f"/api/admin/books/{book_id}", json=body)
    assert response.status_code == 400
    payload = response.json()
    assert payload["code"] == "title_required"
    assert "عنوان الكتاب" in payload["fields"]["title_ar"]

    session = factory()
    try:
        book = session.get(Book, book_id)
        assert book is not None
        assert book.title_ar != "   "
        edition = session.scalar(
            select(Edition).where(Edition.book_id == book_id, Edition.is_current.is_(True))
        )
        assert edition is not None
        # The edition half of the same save must not have committed.
        assert edition.price_centimes != 99900
        assert int(session.scalar(select(func.count(ChangeLog.id))) or 0) == log_count
    finally:
        session.close()


def test_publish_requires_honest_stock_then_is_reversible(editor_app) -> None:
    client, factory = editor_app
    account_id = _sign_in(client, factory)

    session = factory()
    try:
        book = catalog.create_book(session, title_ar="كتاب قيد الإعداد للنشر")
        edition = catalog.create_edition(
            session,
            book,
            slug="publish-me-2026",
            edition_number=1,
            price_centimes=7500,
            stock_state=StockState.UNKNOWN,
        )
        session.commit()
        book_id = book.id
        edition_id = edition.id
    finally:
        session.close()

    refused = client.post(f"/api/admin/editions/{edition_id}/publish")
    assert refused.status_code == 400
    assert refused.json()["fields"]["stock_state"]

    detail = client.get(f"/api/admin/books/{book_id}").json()
    body = _body_from_detail(detail)
    body["edition"]["stock_state"] = "available"
    saved = client.put(f"/api/admin/books/{book_id}", json=body)
    assert saved.status_code == 200

    published = client.post(f"/api/admin/editions/{edition_id}/publish")
    assert published.status_code == 200
    result = published.json()
    assert result["edition"]["isPublished"] is True
    assert result["edition"]["isCurrent"] is True

    # A published edition may not slide back to the neutral draft state —
    # that would make the public page claim a state staff never confirmed.
    live_body = _body_from_detail(result)
    live_body["edition"]["stock_state"] = "unknown"
    refused_unknown = client.put(f"/api/admin/books/{book_id}", json=live_body)
    assert refused_unknown.status_code == 400
    assert refused_unknown.json()["code"] == "published_stock_unknown"
    assert refused_unknown.json()["fields"]["stock_state"]

    session = factory()
    try:
        row = session.scalar(
            select(ChangeLog).where(
                ChangeLog.event == "edition_published",
                ChangeLog.edition_id == edition_id,
            )
        )
        assert row is not None
        assert row.actor_id == account_id
        assert row.edition_id == edition_id
    finally:
        session.close()

    revoked = client.post(f"/api/admin/editions/{edition_id}/unpublish")
    assert revoked.status_code == 200
    assert revoked.json()["edition"]["isPublished"] is False
    assert revoked.json()["edition"]["isCurrent"] is False

    session = factory()
    try:
        row = session.scalar(
            select(ChangeLog).where(
                ChangeLog.event == "edition_unpublished",
                ChangeLog.edition_id == edition_id,
            )
        )
        assert row is not None and row.actor_id == account_id
    finally:
        session.close()
