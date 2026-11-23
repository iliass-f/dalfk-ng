"""Story 2.4 — clone a published edition, publish its lineage (FR-9)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.catalog import Edition
from app.models.change_log import ChangeLog
from app.routers import auth as auth_router
from app.seed import seed_catalog
from app.services import staff
from fastapi.testclient import TestClient
from pyotp.totp import TOTP
from sqlalchemy import select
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
def clone_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session]]]:
    url = f"sqlite:///{tmp_path / 'clone.db'}"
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
        account, _ = staff.create_staff_account(session, "chafika")
        secret = account.totp_secret or ""
        account_id = account.id
        session.commit()
    finally:
        session.close()
    assert (
        client.post(
            "/api/auth/login",
            json={"account_name": "chafika", "code": TOTP(secret).now()},
        ).status_code
        == 200
    )
    return account_id


def _first_book(client: TestClient) -> dict:
    session_book = client.get("/api/admin/books").json()["items"][0]
    response = client.get(f"/api/admin/books/{session_book['id']}")
    assert response.status_code == 200
    return response.json()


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


def test_clone_requires_a_session(clone_app) -> None:
    client, _ = clone_app
    response = client.post("/api/admin/editions/1/clone")
    assert response.status_code == 401
    assert response.json()["detail"] == "يجب تسجيل الدخول أولًا."


def test_clone_carries_what_is_true_and_resets_the_new_printing(clone_app) -> None:
    client, factory = clone_app
    account_id = _sign_in(client, factory)
    detail = _first_book(client)
    source = detail["edition"]

    response = client.post(f"/api/admin/editions/{source['id']}/clone")
    assert response.status_code == 200, response.text
    clone_payload = response.json()
    clone = clone_payload["edition"]

    assert clone["id"] != source["id"]
    assert clone["editionNumber"] == source["editionNumber"] + 1
    # The neutral draft state is mandatory — never the old availability.
    assert clone["stockState"] == "unknown"
    assert clone["isPublished"] is False
    assert clone["isCurrent"] is False
    assert clone["printDate"] is None
    assert clone["isbn"] is None
    assert clone["pageCount"] is None
    # What stays true: price + physical dimensions; the work is the same book.
    assert clone["priceCentimes"] == source["priceCentimes"]
    assert clone["widthMm"] == source["widthMm"]
    assert clone["heightMm"] == source["heightMm"]
    assert clone_payload["titleAr"] == detail["titleAr"]
    assert clone_payload["categoryId"] == detail["categoryId"]
    assert [author["id"] for author in clone_payload["authors"]] == [
        author["id"] for author in detail["authors"]
    ]
    # A readable, unique public URL for the new edition.
    assert clone["slug"] != source["slug"]
    assert str(datetime.now(UTC).year) in clone["slug"]

    session = factory()
    try:
        source_row = session.get(Edition, source["id"])
        clone_row = session.get(Edition, clone["id"])
        assert source_row is not None and clone_row is not None
        # Lineage points newer → older, never the reverse.
        assert clone_row.supersedes_edition_id == source_row.id
        assert source_row.supersedes_edition_id != clone_row.id
        assert [candidate.id for candidate in source_row.superseded_by] == [clone_row.id]
        assert source_row.is_current is True
        assert source_row.is_published is True

        events = {
            row.event: row
            for row in session.scalars(
                select(ChangeLog).where(ChangeLog.edition_id == clone["id"])
            ).all()
        }
        assert {"edition_cloned", "edition_superseded"} <= set(events)
        for event in ("edition_cloned", "edition_superseded"):
            assert events[event].actor_id == account_id
    finally:
        session.close()


def test_publishing_the_clone_moves_the_graph_and_the_public_page(clone_app) -> None:
    client, factory = clone_app
    _sign_in(client, factory)
    detail = _first_book(client)
    source = detail["edition"]

    cloned = client.post(f"/api/admin/editions/{source['id']}/clone").json()
    clone = cloned["edition"]

    # A clone cannot go live on the neutral draft stock (FR-12).
    refused = client.post(f"/api/admin/editions/{clone['id']}/publish")
    assert refused.status_code == 400
    assert refused.json()["code"] == "publish_stock_unknown"

    body = _body_from_detail(cloned)
    body["edition"]["stock_state"] = "available"
    saved = client.put(f"/api/admin/books/{detail['id']}", json=body)
    assert saved.status_code == 200, saved.text

    published = client.post(f"/api/admin/editions/{clone['id']}/publish")
    assert published.status_code == 200, published.text
    result = published.json()["edition"]
    assert result["isPublished"] is True
    assert result["isCurrent"] is True

    session = factory()
    try:
        old = session.get(Edition, source["id"])
        new = session.get(Edition, clone["id"])
        assert old is not None and new is not None
        assert new.is_current is True
        assert old.is_current is False
        # The graph direction is immutable: only the newer edition points back.
        assert new.supersedes_edition_id == old.id
        assert old.supersedes_edition_id != new.id
        assert [candidate.id for candidate in old.superseded_by] == [new.id]
    finally:
        session.close()

    old_public = client.get(f"/api/internal/books/{source['slug']}").json()
    assert old_public["isCurrent"] is False
    assert old_public["passportState"] == "superseded"
    assert old_public["successor"]["url"] == f"/books/{clone['slug']}"

    new_public = client.get(f"/api/internal/books/{clone['slug']}").json()
    assert new_public["isCurrent"] is True
    assert new_public["passportState"] == "current"
    assert new_public["successor"] is None


def test_cloning_a_draft_is_refused_in_arabic(clone_app) -> None:
    client, factory = clone_app
    _sign_in(client, factory)
    detail = _first_book(client)
    clone = client.post(f"/api/admin/editions/{detail['edition']['id']}/clone").json()

    response = client.post(f"/api/admin/editions/{clone['edition']['id']}/clone")
    assert response.status_code == 400
    payload = response.json()
    assert payload["code"] == "clone_source_unpublished"
    assert "غير منشورة" in payload["detail"]
