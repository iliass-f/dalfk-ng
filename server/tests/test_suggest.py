"""Story 1.16 — `/api/suggest` suggestions with the search normalization.

Top 5 books + 3 authors, Arabic-folded matching, its own 300/min/IP window,
and a measured p95 inside the interactive budget. The endpoint reads the same
FTS index as `/api/search`; authors are small enough to normalize in-process
without another table.
"""

from __future__ import annotations

import time
from collections.abc import Iterator

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.seed import seed_catalog
from app.services.ratelimit import SlidingWindowLimiter
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def suggest_app(tmp_path) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings]]:
    url = f"sqlite:///{tmp_path / 'suggest.db'}"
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
    app.state.suggest_rate_limiter = SlidingWindowLimiter(limit=300)
    yield TestClient(app), factory, settings
    engine.dispose()


def test_suggest_returns_at_most_five_books_and_three_authors(suggest_app) -> None:
    client, _, _ = suggest_app

    payload = client.get("/api/suggest", params={"q": "القانون"}).json()

    assert payload["query"] == "القانون"
    assert 0 < len(payload["books"]) <= 5
    assert len(payload["authors"]) <= 3
    assert all(book["url"].startswith("/books/") for book in payload["books"])
    assert all(book["titleAr"] for book in payload["books"])
    assert all(author["url"].startswith("/authors/") for author in payload["authors"])


def test_suggest_normalizes_arabic_like_search(suggest_app) -> None:
    client, _, _ = suggest_app

    plain = client.get("/api/suggest", params={"q": "المرابط"}).json()
    diacritics = client.get("/api/suggest", params={"q": "المرابطُ"}).json()

    assert plain["authors"], "the seed author المرابط should be suggested"
    assert [author["slug"] for author in plain["authors"]] == [
        author["slug"] for author in diacritics["authors"]
    ]


def test_suggest_matches_book_title_prefixes(suggest_app) -> None:
    client, _, _ = suggest_app

    payload = client.get("/api/suggest", params={"q": "قانون الشغ"}).json()

    assert payload["books"]
    assert any("قانون الشغل" in book["titleAr"] for book in payload["books"])
    assert all(book["url"].startswith("/books/") for book in payload["books"])


def test_empty_suggest_query_is_an_honest_empty_result(suggest_app) -> None:
    client, _, _ = suggest_app

    payload = client.get("/api/suggest", params={"q": "   "}).json()

    assert payload == {"query": "", "books": [], "authors": []}


def test_suggest_stays_within_the_hundred_millisecond_budget(suggest_app) -> None:
    client, _, _ = suggest_app
    client.get("/api/suggest", params={"q": "القانون"})  # warm the index

    durations = []
    for _ in range(20):
        started = time.perf_counter()
        assert client.get("/api/suggest", params={"q": "القانون المدني"}).status_code == 200
        durations.append(time.perf_counter() - started)

    durations.sort()
    p95 = durations[max(0, int(len(durations) * 0.95) - 1)]
    assert p95 < 0.1, f"p95 was {p95 * 1000:.1f} ms"


def test_suggest_has_its_own_three_hundred_per_minute_window(suggest_app) -> None:
    client, _, _ = suggest_app
    assert client.app.state.suggest_rate_limiter.limit == 300
    assert client.app.state.search_rate_limiter.limit == 60

    client.app.state.suggest_rate_limiter = SlidingWindowLimiter(limit=2)
    headers = {"X-Forwarded-For": "203.0.113.11"}
    assert client.get("/api/suggest", params={"q": "قانون"}, headers=headers).status_code == 200
    assert client.get("/api/suggest", params={"q": "قانون"}, headers=headers).status_code == 200
    limited = client.get("/api/suggest", params={"q": "قانون"}, headers=headers)
    assert limited.status_code == 429
    assert "اقتراحات" in limited.json()["detail"]
    assert limited.headers["Retry-After"]
