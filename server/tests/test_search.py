"""Legal-structure search (Story 1.9): Arabic normalization, grouping, limits.

The FTS index is built from the real seed catalog so these tests exercise the
same path the API serves — normalization at index and query time, role counts,
the empty-state categories, and the graceful rate limit.
"""

import time
import unittest.mock
from collections.abc import Iterator

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models import ChangeLog
from app.models.enums import LegalRole, StockState
from app.seed import seed_catalog
from app.services import catalog, listing
from app.services.ratelimit import SlidingWindowLimiter
from app.services.search import normalize_arabic
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def search_app(tmp_path) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings]]:
    url = f"sqlite:///{tmp_path / 'search.db'}"
    engine = create_db_engine(url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)

    session = factory()
    try:
        seed_catalog(session)
        session.commit()
    finally:
        session.close()

    settings = get_settings().model_copy(
        update={"database_url": url, "internal_api_token": None}
    )
    app = create_app(settings)
    app.state.search_rate_limiter = SlidingWindowLimiter(limit=1000)
    yield TestClient(app), factory, settings
    engine.dispose()


def test_arabic_normalization_folds_tashkeel_and_alef_forms() -> None:
    assert normalize_arabic("القانونُ") == "القانون"
    assert normalize_arabic("أحكام") == normalize_arabic("احكام")
    assert normalize_arabic("إثبات") == normalize_arabic("اثبات")
    assert normalize_arabic("مُسْتَنْد") == normalize_arabic("مستند")


def test_exact_arabic_query_returns_grouped_results(search_app) -> None:
    client, _, _ = search_app

    response = client.get("/api/search", params={"q": "القانون المدني"})
    assert response.status_code == 200
    payload = response.json()

    assert payload["query"] == "القانون المدني"
    assert payload["totalItems"] > 0
    assert payload["groups"]
    assert sum(group["count"] for group in payload["groups"]) == payload["totalItems"]

    roles = {group["role"] for group in payload["groups"]}
    assert roles <= {role.value for role in LegalRole}
    for group in payload["groups"]:
        assert group["count"] >= 1
        assert group["items"]
        assert all(item["url"].startswith("/books/") for item in group["items"])
        assert all(item["titleAr"] for item in group["items"])


def test_query_text_is_normalized_on_the_way_in(search_app) -> None:
    client, _, _ = search_app

    plain = client.get("/api/search", params={"q": "احكام"}).json()
    diacritics = client.get("/api/search", params={"q": "أَحْكَام"}).json()

    assert plain["totalItems"] > 0
    assert plain["totalItems"] == diacritics["totalItems"]


def test_no_results_echo_the_query_and_offer_three_categories(search_app) -> None:
    client, _, _ = search_app

    payload = client.get("/api/search", params={"q": "لايوجدكتاببهذالاسم"}).json()
    assert payload["totalItems"] == 0
    assert payload["groups"] == []
    assert len(payload["suggestedCategories"]) == 3
    assert all(category["slug"] and category["nameAr"] for category in payload["suggestedCategories"])


def test_search_index_refreshes_after_a_catalog_change(search_app) -> None:
    client, factory, _ = search_app

    assert client.get("/api/search", params={"q": "طبعة جديدة فريدة"}).json()["totalItems"] == 0

    session = factory()
    try:
        book = catalog.create_book(
            session,
            title_ar="طبعة جديدة فريدة",
            legal_role=LegalRole.DOCTRINE,
        )
        edition = catalog.create_edition(
            session,
            book,
            slug="unique-new-book",
            edition_number=1,
            price_centimes=5000,
            stock_state=StockState.AVAILABLE,
        )
        catalog.publish_edition(session, edition)
        catalog.set_current_edition(session, edition)
        session.commit()
    finally:
        session.close()

    payload = client.get("/api/search", params={"q": "طبعة جديدة فريدة"}).json()
    assert payload["totalItems"] == 1
    assert payload["groups"][0]["items"][0]["slug"] == "unique-new-book"


def test_search_response_stays_within_the_interactive_budget(search_app) -> None:
    client, _, _ = search_app
    client.get("/api/search", params={"q": "القانون"})  # warm the index

    started = time.perf_counter()
    for _ in range(5):
        assert client.get("/api/search", params={"q": "قانون الشغل"}).status_code == 200
    elapsed = (time.perf_counter() - started) / 5

    # NFR-5's full 100-concurrent measurement belongs to Epic 4; this guards
    # the seed-scale path from becoming pathologically slow in the meantime.
    assert elapsed < 1.0


def test_search_is_throttled_gracefully_after_sixty_requests(search_app) -> None:
    client, _, _ = search_app
    client.app.state.search_rate_limiter = SlidingWindowLimiter(limit=60)

    statuses = [
        client.get("/api/search", params={"q": "قانون"}, headers={"X-Forwarded-For": "203.0.113.9"}).status_code
        for _ in range(61)
    ]
    assert statuses[:60] == [200] * 60
    assert statuses[60] == 429

    limited = client.get(
        "/api/search", params={"q": "قانون"}, headers={"X-Forwarded-For": "203.0.113.9"}
    )
    assert limited.status_code == 429
    assert "طلبات بحث كثيرة" in limited.json()["detail"]
    assert limited.headers["Retry-After"]


def test_search_rate_limit_can_be_disabled_for_the_load_test(search_app) -> None:
    """Story 4.5: NFR-5 measures raw search latency on the rehearsal stack.

    The anti-abuse window stays on in production; the load run sets
    ``DALFK_SEARCH_RATE_LIMIT_ENABLED=false`` so 100 concurrent requests measure
    the search path instead of the throttle. Any 429 in the report is a gate
    failure, never a fast pass.
    """
    _, _, settings = search_app
    app = create_app(settings.model_copy(update={"search_rate_limit_enabled": False}))
    client = TestClient(app)

    statuses = [
        client.get(
            "/api/search",
            params={"q": "قانون"},
            headers={"X-Forwarded-For": "203.0.113.10"},
        ).status_code
        for _ in range(70)
    ]

    assert statuses == [200] * 70


def test_category_shelf_is_cached_by_catalog_revision(search_app) -> None:
    """The shelf costs ~228 ms of Python per uncached call on the 1 GB
    droplet — GIL-bound, so every concurrent search queued behind it.
    It only changes when the catalog changes, so the router caches it by
    the change-log revision and recomputes exactly once per revision.
    """
    client, factory, _ = search_app

    calls = {"n": 0}
    real_category_index = listing.category_index

    def counting(session: Session) -> list[dict]:
        calls["n"] += 1
        return real_category_index(session)

    with (
        unittest.mock.patch.object(listing, "category_index", counting),
    ):
        first = client.get("/api/search", params={"q": "قانون"}).json()
        second = client.get("/api/search", params={"q": "المسطرة"}).json()
        assert calls["n"] == 1

        # A catalog change (new change_log row) invalidates the cache.
        with factory() as session:
            session.add(ChangeLog(event="test_reindex"))
            session.commit()
        third = client.get("/api/search", params={"q": "قانون"}).json()
        assert calls["n"] == 2

    assert first["suggestedCategories"] == second["suggestedCategories"]
    assert third["suggestedCategories"] == first["suggestedCategories"]
