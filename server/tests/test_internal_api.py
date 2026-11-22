"""Internal builder API (Story 1.5) — pagination, filters and the fences.

The tests drive the real FastAPI app against a seeded SQLite file, because the
listing queries are the contract the prerender depends on: if a page count or
a stock filter drifts, the builder silently publishes the wrong catalog.
"""

from collections.abc import Iterator

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.catalog import Edition
from app.models.enums import StockState
from app.seed import seed_catalog
from app.services import catalog
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def catalog_app(tmp_path) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings]]:
    url = f"sqlite:///{tmp_path / 'catalog.db'}"
    engine = create_db_engine(url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)

    session = factory()
    try:
        seed_catalog(session)
        # An honest empty shelf: a real category with no published work.
        catalog.create_category(session, slug="empty-shelf", name_ar="رف فارغ")
        session.commit()
    finally:
        session.close()

    settings = get_settings().model_copy(
        update={"database_url": url, "internal_api_token": None}
    )
    yield TestClient(create_app(settings)), factory, settings
    engine.dispose()


def test_catalog_is_paginated_at_24_per_page(catalog_app) -> None:
    client, _, _ = catalog_app

    first = client.get("/api/internal/catalog")
    second = client.get("/api/internal/catalog", params={"page": 2})

    assert first.status_code == 200
    payload = first.json()
    assert payload["perPage"] == 24
    assert payload["totalItems"] == 35  # one card per work's current edition
    assert payload["totalPages"] == 2
    assert len(payload["items"]) == 24
    assert len(second.json()["items"]) == 11

    # No card is repeated across pages: pagination is stable.
    first_slugs = {item["slug"] for item in payload["items"]}
    second_slugs = {item["slug"] for item in second.json()["items"]}
    assert first_slugs.isdisjoint(second_slugs)


def test_catalog_cards_carry_the_book_card_fields(catalog_app) -> None:
    client, _, _ = catalog_app

    item = client.get("/api/internal/catalog").json()["items"][0]

    assert item["url"].startswith("/books/")
    assert item["titleAr"]
    assert item["authorLine"]
    assert isinstance(item["priceCentimes"], int)
    assert item["stockState"] in {"available", "on-order", "out-of-print"}
    assert item["category"]["slug"]


def test_stock_filter_returns_exact_sets(catalog_app) -> None:
    client, _, _ = catalog_app

    counts = client.get("/api/internal/catalog").json()["stockCounts"]
    for slug in ("available", "on-order", "out-of-print"):
        response = client.get("/api/internal/catalog", params={"stock": slug})
        payload = response.json()
        assert response.status_code == 200
        assert payload["totalItems"] == counts[slug]
        assert {item["stockState"] for item in payload["items"]} == {slug}

    bad = client.get("/api/internal/catalog", params={"stock": "metaphysical"})
    assert bad.status_code == 400


def test_superseded_editions_are_not_catalog_cards(catalog_app) -> None:
    client, _, _ = catalog_app

    payload = client.get("/api/internal/catalog").json()

    # 44 seeded editions, 35 works: only the current edition of each work is
    # browsable; the archive lives behind the book page (Story 1.6).
    assert payload["totalItems"] == 35


def test_category_listing_and_the_empty_shelf(catalog_app) -> None:
    client, _, _ = catalog_app

    category = client.get("/api/internal/catalog", params={"category": "civil-law"})
    assert category.status_code == 200
    assert category.json()["totalItems"] > 0
    assert all(
        item["category"]["slug"] == "civil-law" for item in category.json()["items"]
    )

    empty = client.get("/api/internal/catalog", params={"category": "empty-shelf"})
    assert empty.status_code == 200
    assert empty.json()["items"] == []
    assert empty.json()["totalItems"] == 0
    assert empty.json()["totalPages"] == 1

    missing = client.get("/api/internal/catalog", params={"category": "no-such-shelf"})
    assert missing.status_code == 404


def test_author_index_and_listing(catalog_app) -> None:
    client, _, _ = catalog_app

    authors = client.get("/api/internal/authors").json()["items"]
    assert len(authors) == 14
    author = next(entry for entry in authors if entry["bookCount"] > 0)

    detail = client.get(f"/api/internal/authors/{author['slug']}")
    assert detail.status_code == 200
    assert detail.json()["nameAr"] == author["nameAr"]

    listing = client.get("/api/internal/catalog", params={"author": author["slug"]})
    assert listing.status_code == 200
    assert listing.json()["totalItems"] == author["bookCount"]
    assert all(
        author["slug"] in {entry["slug"] for entry in item["authors"]}
        for item in listing.json()["items"]
    )


def test_sitemap_lists_canonical_paths_only(catalog_app) -> None:
    client, _, _ = catalog_app

    payload = client.get("/api/internal/sitemap").json()
    paths = payload["paths"]

    assert {"/", "/catalog", "/catalog/page/2", "/categories", "/authors"} <= set(paths)
    assert "/categories/civil-law" in paths
    assert "/sitemap.xml" in paths
    assert all("stock=" not in path for path in paths)
    assert all("/page/1" not in path for path in paths)


def test_internal_api_token_is_a_second_fence(catalog_app) -> None:
    _, _, settings = catalog_app
    secured = settings.model_copy(
        update={"internal_api_token": SecretStr("builder-only-token")}
    )
    client = TestClient(create_app(secured))

    assert client.get("/api/internal/catalog").status_code == 401
    assert (
        client.get(
            "/api/internal/catalog",
            headers={"X-Internal-Token": "wrong"},
        ).status_code
        == 401
    )
    assert (
        client.get(
            "/api/internal/catalog",
            headers={"X-Internal-Token": "builder-only-token"},
        ).status_code
        == 200
    )


def test_rebuild_state_moves_when_the_catalog_changes(catalog_app) -> None:
    client, factory, _ = catalog_app

    before = client.get("/api/internal/rebuild-state").json()
    assert before["ingestActive"] is False
    assert int(before["revision"]) > 0

    session = factory()
    try:
        edition = (
            session.query(Edition).filter(Edition.is_current.is_(True)).first()
        )
        assert edition is not None
        catalog.set_stock_state(session, edition, StockState.ON_ORDER)
        session.commit()
    finally:
        session.close()

    after = client.get("/api/internal/rebuild-state").json()
    assert int(after["revision"]) > int(before["revision"])
