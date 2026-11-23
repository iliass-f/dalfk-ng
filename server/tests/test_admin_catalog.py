"""Story 2.2 — the session-gated admin catalog list and SPA deep links."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.catalog import Book
from app.models.enums import StockState
from app.routers import auth as auth_router
from app.seed import seed_catalog
from app.services import catalog, staff
from fastapi.testclient import TestClient
from pyotp.totp import TOTP
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker


def _settings(url: str, **updates) -> Settings:
    return get_settings().model_copy(
        update={
            "database_url": url,
            "internal_api_token": None,
            "login_rate_limit_enabled": False,
            **updates,
        }
    )


@pytest.fixture
def admin_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session]]]:
    url = f"sqlite:///{tmp_path / 'admin.db'}"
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


def _sign_in(client: TestClient, factory: sessionmaker[Session]) -> None:
    session = factory()
    try:
        account, _ = staff.create_staff_account(session, "chafika")
        secret = account.totp_secret or ""
        session.commit()
    finally:
        session.close()
    response = client.post(
        "/api/auth/login",
        json={"account_name": "chafika", "code": TOTP(secret).now()},
    )
    assert response.status_code == 200


def test_admin_books_requires_a_session(admin_app) -> None:
    client, _ = admin_app
    response = client.get("/api/admin/books")
    assert response.status_code == 401
    body = response.json()
    assert body["detail"] == "يجب تسجيل الدخول أولًا."
    # No catalog data leaks with the refusal.
    assert "items" not in body


def test_admin_books_list_includes_drafts_and_paginates(admin_app) -> None:
    client, factory = admin_app
    _sign_in(client, factory)

    session = factory()
    try:
        total_books = int(session.scalar(select(func.count(Book.id))) or 0)
    finally:
        session.close()
    assert total_books > 25  # the fixture set spans two admin pages

    first = client.get("/api/admin/books")
    assert first.status_code == 200
    payload = first.json()
    assert payload["page"] == 1
    assert payload["perPage"] == 25
    assert payload["totalItems"] == total_books
    assert len(payload["items"]) == 25
    assert payload["totalPages"] >= 2

    row = payload["items"][0]
    assert row["titleAr"]
    assert row["authorLine"]
    assert row["edition"] is not None
    assert row["edition"]["stockState"] in {
        "available",
        "on_order",
        "out_of_print",
        "unknown",
    }

    second = client.get("/api/admin/books?page=2")
    assert second.status_code == 200
    assert second.json()["page"] == 2
    first_ids = {item["id"] for item in payload["items"]}
    second_ids = {item["id"] for item in second.json()["items"]}
    assert first_ids.isdisjoint(second_ids)

    # A stale page number lands on the last real page, not a false empty list.
    far = client.get("/api/admin/books?page=99")
    assert far.status_code == 200
    assert far.json()["page"] == far.json()["totalPages"]
    assert far.json()["items"]


def test_admin_books_include_unpublished_drafts(admin_app) -> None:
    """Admin truth is wider than public truth: drafts and neutral stock show."""
    client, factory = admin_app
    _sign_in(client, factory)

    session = factory()
    try:
        book = catalog.create_book(session, title_ar="مسودة قيد الإعداد")
        catalog.create_edition(
            session,
            book,
            slug="draft-under-preparation",
            edition_number=1,
            price_centimes=5000,
            stock_state=StockState.UNKNOWN,
        )
        session.commit()
    finally:
        session.close()

    response = client.get("/api/admin/books", params={"q": "مسودة قيد الإعداد"})
    assert response.status_code == 200
    items = response.json()["items"]
    assert len(items) == 1
    row = items[0]
    assert row["edition"]["isPublished"] is False
    assert row["edition"]["stockState"] == "unknown"


def test_admin_books_search_matches_titles_and_authors(admin_app) -> None:
    client, factory = admin_app
    _sign_in(client, factory)

    response = client.get("/api/admin/books", params={"q": "المدني"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["query"] == "المدني"
    assert payload["items"]
    assert all(
        "المدني" in item["titleAr"]
        or "المدني" in (item["titleFr"] or "")
        or "المدني" in item["authorLine"]
        for item in payload["items"]
    )

    empty = client.get("/api/admin/books", params={"q": "لا-يوجد-هذا-العنوان"})
    assert empty.status_code == 200
    assert empty.json()["items"] == []
    assert empty.json()["totalItems"] == 0


def test_admin_spa_deep_links_fall_back_to_index(tmp_path: Path) -> None:
    admin_root = tmp_path / "admin-dist"
    (admin_root / "assets").mkdir(parents=True)
    (admin_root / "index.html").write_text("<html>admin shell</html>", "utf-8")
    (admin_root / "assets" / "app.js").write_text("console.log(1)", "utf-8")

    client = TestClient(
        create_app(
            _settings(f"sqlite:///{tmp_path / 'spa.db'}", admin_root=admin_root)
        ),
        base_url="https://testserver",
    )

    direct = client.get("/admin/")
    assert direct.status_code == 200
    assert "admin shell" in direct.text

    # A client route refreshed in the browser must return the SPA, not 404.
    deep = client.get("/admin/books")
    assert deep.status_code == 200
    assert "admin shell" in deep.text

    asset = client.get("/admin/assets/app.js")
    assert asset.status_code == 200

    # A genuinely missing asset stays a 404 so a broken bundle is visible.
    assert client.get("/admin/assets/missing.js").status_code == 404
