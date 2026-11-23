"""Story 4.2 — the admin stats surface reads the shop's own event log.

The numbers come from `analytics_events` and `change_log`, server-side; no
third-party tracker and no PII payload is ever returned. The surface must be
honest on an empty database and grow as later epics begin recording events.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.routers import auth as auth_router
from app.services import change_log, staff
from fastapi.testclient import TestClient
from pyotp.totp import TOTP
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
def admin_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session]]]:
    url = f"sqlite:///{tmp_path / 'stats.db'}"
    engine = create_db_engine(url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)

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


def test_stats_requires_a_session(admin_app) -> None:
    client, _ = admin_app

    response = client.get("/api/admin/stats")

    assert response.status_code == 401
    assert "items" not in response.json()


def test_stats_starts_from_the_attribution_row(admin_app) -> None:
    """Creating the staff account is itself a logged change (Story 2.1)."""
    client, factory = admin_app
    _sign_in(client, factory)

    response = client.get("/api/admin/stats")
    assert response.status_code == 200
    body = response.json()

    assert body["analytics"] == {"total": 0, "events": []}
    assert body["catalog"]["total"] == 1
    assert body["catalog"]["events"] == [
        {
            "event": "user_created",
            "count": 1,
            "lastAt": body["catalog"]["events"][0]["lastAt"],
        }
    ]
    assert body["generatedAt"]


def test_stats_reads_the_shops_own_tables_without_payloads(admin_app) -> None:
    client, factory = admin_app
    _sign_in(client, factory)

    session = factory()
    try:
        change_log.append(session, "edition_published", payload={"edition_id": 1})
        change_log.append(session, "edition_published", payload={"edition_id": 2})
        change_log.append(
            session,
            "stock_changed",
            payload={"from": "available", "to": "out_of_print"},
        )
        change_log.append_analytics(session, "contact_tap", path="/about")
        change_log.append_analytics(session, "contact_tap", path="/gulf")
        change_log.append_analytics(session, "qr_scan", path="/books/x")
        session.commit()
    finally:
        session.close()

    body = client.get("/api/admin/stats").json()

    assert body["catalog"]["total"] == 4  # 3 seeded changes + user_created
    assert body["analytics"]["total"] == 3

    catalog = {row["event"]: row for row in body["catalog"]["events"]}
    assert catalog["edition_published"]["count"] == 2
    assert catalog["stock_changed"]["count"] == 1
    assert catalog["user_created"]["count"] == 1
    assert catalog["edition_published"]["lastAt"]

    analytics = body["analytics"]["events"]
    # Highest count first, so the surface reads as usage, not alphabet soup.
    assert analytics[0]["event"] == "contact_tap"
    assert analytics[0]["count"] == 2

    for row in analytics + body["catalog"]["events"]:
        assert "payload" not in row
        assert "path" not in row
