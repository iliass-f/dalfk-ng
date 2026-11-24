"""Story 5.8 — contact taps on the Gulf welcome mat (FR-25, SC-12).

The page is static; a tap sends one fire-and-forget event to the shop's own
``analytics_events`` table. Only the page and the channel are stored — no
identity, no phone, no referrer — and the admin stats surface reads the count
with no schema change.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.analytics import AnalyticsEvent
from app.services import listing, stats
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker


def _settings(tmp_path: Path) -> Settings:
    return get_settings().model_copy(
        update={
            "environment": "test",
            "database_url": f"sqlite:///{tmp_path / 'taps.db'}",
            "internal_api_token": None,
            "login_rate_limit_enabled": False,
        }
    )


@pytest.fixture
def taps_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings]]:
    settings = _settings(tmp_path)
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    client = TestClient(create_app(settings), base_url="https://testserver")
    try:
        yield client, factory, settings
    finally:
        engine.dispose()


def _tap(channel: str = "whatsapp", page: str = "gulf") -> dict[str, str]:
    return {"channel": channel, "page": page}


def test_a_whatsapp_tap_lands_in_analytics_with_no_identity(taps_app) -> None:
    client, factory, _ = taps_app

    response = client.post("/api/analytics/contact-tap", json=_tap("whatsapp"))

    assert response.status_code == 204
    with factory() as session:
        rows = session.scalars(select(AnalyticsEvent)).all()
        assert len(rows) == 1
        row = rows[0]
        assert row.event == "contact_tap"
        assert row.path == "/pages/gulf"
        assert row.payload == {"channel": "whatsapp", "page": "gulf"}

        overview = stats.overview(session)
        event = next(
            item
            for item in overview["analytics"]["events"]
            if item["event"] == "contact_tap"
        )
        assert event["count"] == 1
        assert event["lastAt"]


def test_the_email_channel_is_counted_separately(taps_app) -> None:
    client, factory, _ = taps_app

    assert (
        client.post("/api/analytics/contact-tap", json=_tap("whatsapp")).status_code
        == 204
    )
    assert (
        client.post("/api/analytics/contact-tap", json=_tap("email")).status_code
        == 204
    )

    with factory() as session:
        rows = session.scalars(
            select(AnalyticsEvent).order_by(AnalyticsEvent.id)
        ).all()
        assert [row.payload["channel"] for row in rows] == ["whatsapp", "email"]
        overview = stats.overview(session)
    assert overview["analytics"]["total"] == 2


@pytest.mark.parametrize(
    "body",
    [
        {"channel": "telegram", "page": "gulf"},
        {"channel": "", "page": "gulf"},
        {"channel": "whatsapp", "page": "home"},
        {"channel": "whatsapp", "page": ""},
    ],
)
def test_unknown_pages_or_channels_are_refused_without_a_row(
    taps_app, body: dict[str, str]
) -> None:
    client, factory, _ = taps_app

    response = client.post("/api/analytics/contact-tap", json=body)

    assert response.status_code == 400
    assert response.json()["code"] == "unknown_contact_tap"
    assert response.json()["detail"]
    with factory() as session:
        assert session.scalars(select(AnalyticsEvent)).all() == []


def test_taps_are_throttled_per_ip(taps_app) -> None:
    client, factory, _ = taps_app

    for _ in range(30):
        assert (
            client.post("/api/analytics/contact-tap", json=_tap()).status_code == 204
        )

    throttled = client.post("/api/analytics/contact-tap", json=_tap())

    assert throttled.status_code == 429
    assert throttled.headers["Retry-After"]
    assert "محاولات" in throttled.json()["detail"]
    with factory() as session:
        assert len(session.scalars(select(AnalyticsEvent)).all()) == 30


def test_the_gulf_page_is_a_canonical_sitemap_url(tmp_path: Path) -> None:
    engine = create_db_engine(f"sqlite:///{tmp_path / 'sitemap.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    with factory() as session:
        payload = listing.sitemap_paths(session, with_views=True)

    assert "/pages/gulf" in payload["paths"]
    assert "/pages/gulf" in payload["prerender"]
    engine.dispose()
