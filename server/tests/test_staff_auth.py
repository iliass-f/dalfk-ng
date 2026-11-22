"""Story 2.1 — named accounts, TOTP sign-in, lockout, sessions and attribution."""

from __future__ import annotations

import base64
from collections.abc import Iterator
from datetime import UTC, timedelta
from typing import NamedTuple

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.catalog import Edition
from app.models.change_log import ChangeLog
from app.models.enums import ActorKind, StockState
from app.routers import auth as auth_router
from app.seed import seed_catalog
from app.services import catalog, staff
from fastapi.testclient import TestClient
from pyotp.totp import TOTP
from sqlalchemy.orm import Session, sessionmaker


def _settings(url: str, *, rate_limit: bool = False) -> Settings:
    return get_settings().model_copy(
        update={
            "database_url": url,
            "internal_api_token": None,
            "login_rate_limit_enabled": rate_limit,
        }
    )


@pytest.fixture
def auth_app(
    tmp_path,
) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings]]:
    url = f"sqlite:///{tmp_path / 'auth.db'}"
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
    settings = _settings(url)
    # The secure session cookie is only sent over HTTPS; TestClient uses it.
    client = TestClient(create_app(settings), base_url="https://testserver")
    yield client, factory, settings
    engine.dispose()


class StaffFixture(NamedTuple):
    id: int
    secret: str
    qr: str


def _create_staff(factory, name: str = "chafika") -> StaffFixture:
    session = factory()
    try:
        account, qr = staff.create_staff_account(session, name)
        assert account.password_hash is None
        assert qr.startswith("data:image/png;base64,")
        auth = StaffFixture(account.id, account.totp_secret or "", qr)
        session.commit()
        return auth
    finally:
        session.close()


def _login(client: TestClient, name: str, secret: str, **extra):
    return client.post(
        "/api/auth/login",
        json={"account_name": name, "code": TOTP(secret).now(), **extra},
    )


def test_staff_account_creation_is_totp_only_with_a_real_qr(auth_app) -> None:
    client, factory, _ = auth_app
    account = _create_staff(factory, "chafika")

    # The QR is a real PNG, not a placeholder.
    png = base64.b64decode(account.qr.split(",", 1)[1])
    assert png.startswith(b"\x89PNG\r\n\x1a\n")

    session = factory()
    try:
        row = session.get(staff.StaffAccount, account.id)
        assert row is not None
        assert row.password_hash is None
        assert row.totp_secret
        assert row.can_manage_users is False
    finally:
        session.close()


def test_totp_login_sets_a_secure_sliding_cookie(auth_app) -> None:
    client, factory, _ = auth_app
    account = _create_staff(factory, "chafika")

    response = _login(client, "chafika", account.secret)
    assert response.status_code == 200
    assert response.json()["account"] == {
        "account_name": "chafika",
        "can_manage_users": False,
    }
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie
    assert "Secure" in cookie
    assert "SameSite=strict" in cookie
    assert "Max-Age=43200" in cookie

    session = client.get("/api/auth/session")
    assert session.status_code == 200
    assert session.json()["account"]["account_name"] == "chafika"

    logout = client.post("/api/auth/logout")
    assert logout.status_code == 200
    assert "Max-Age=0" in logout.headers["set-cookie"]
    assert client.get("/api/auth/session").status_code == 401


def test_wrong_code_ten_times_locks_for_five_minutes(auth_app) -> None:
    client, factory, _ = auth_app
    account = _create_staff(factory, "chafika")

    responses = [
        client.post("/api/auth/login", json={"account_name": "chafika", "code": "000000"})
        for _ in range(10)
    ]
    assert [response.status_code for response in responses] == [401] * 10

    locked = _login(client, "chafika", account.secret)
    assert locked.status_code == 423
    assert "الحساب مقفل مؤقتًا" in locked.json()["detail"]
    assert locked.headers["Retry-After"] == "300"

    # After the lock window, the correct code works again. Drive the service
    # clock rather than sleeping five minutes.
    session = factory()
    try:
        row = session.get(staff.StaffAccount, account.id)
        assert row is not None and row.locked_until is not None
        future = row.locked_until + timedelta(seconds=1)
        if future.tzinfo is None:
            future = future.replace(tzinfo=UTC)
        outcome = staff.authenticate(
            session,
            "chafika",
            code=TOTP(account.secret).now(),
            now=future,
        )
        assert outcome.account is not None
        session.commit()
    finally:
        session.close()


def test_owner_bootstrap_uses_argon2id_and_password_plus_optional_code(auth_app) -> None:
    _, factory, settings = auth_app
    session = factory()
    try:
        owner, secret, qr = staff.create_owner(
            session, "owner", "correct horse battery", enroll_totp=True
        )
        assert owner.password_hash is not None
        assert owner.password_hash.startswith("$argon2id$")
        assert owner.can_manage_users is True
        assert secret and qr and qr.startswith("data:image/png;base64,")
        session.commit()
        owner_id = owner.id
    finally:
        session.close()

    client = TestClient(
        create_app(_settings(settings.database_url)),
        base_url="https://testserver",
    )
    code = TOTP(secret).now()
    assert (
        client.post(
            "/api/auth/login",
            json={"account_name": "owner", "password": "wrong password", "code": code},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/auth/login",
            json={"account_name": "owner", "password": "correct horse battery"},
        ).status_code
        == 401
    )
    ok = client.post(
        "/api/auth/login",
        json={
            "account_name": "owner",
            "password": "correct horse battery",
            "code": code,
        },
    )
    assert ok.status_code == 200
    assert ok.json()["account"]["can_manage_users"] is True

    session = factory()
    try:
        assert session.get(staff.StaffAccount, owner_id) is not None
        session.rollback()
    finally:
        session.close()


def test_owner_without_totp_signs_in_with_password_only(auth_app) -> None:
    _, factory, settings = auth_app
    session = factory()
    try:
        staff.create_owner(session, "owner", "correct horse battery")
        session.commit()
    finally:
        session.close()

    client = TestClient(
        create_app(_settings(settings.database_url)),
        base_url="https://testserver",
    )
    response = client.post(
        "/api/auth/login",
        json={"account_name": "owner", "password": "correct horse battery"},
    )
    assert response.status_code == 200


def test_login_rate_limit_is_five_per_minute_per_ip(tmp_path) -> None:
    url = f"sqlite:///{tmp_path / 'rate.db'}"
    engine = create_db_engine(url)
    Base.metadata.create_all(engine)
    auth_router.limiter.reset()
    client = TestClient(
        create_app(_settings(url, rate_limit=True)), base_url="https://testserver"
    )

    statuses = [
        client.post(
            "/api/auth/login",
            json={"account_name": "nobody", "code": "000000"},
            headers={"X-Forwarded-For": "198.51.100.7"},
        ).status_code
        for _ in range(6)
    ]
    assert statuses[:5] == [401] * 5
    assert statuses[5] == 429
    engine.dispose()


def test_authenticated_mutation_is_attributed_to_the_staff_account(auth_app) -> None:
    client, factory, _ = auth_app
    account = _create_staff(factory, "chafika")

    assert _login(client, "chafika", account.secret).status_code == 200
    session = factory()
    try:
        edition = session.query(Edition).filter(Edition.slug == "code-travail-2023").one()
        catalog.set_stock_state(
            session,
            edition,
            StockState.ON_ORDER,
            actor_id=account.id,
        )
        session.commit()

        latest = session.query(ChangeLog).order_by(ChangeLog.id.desc()).first()
        assert latest is not None
        assert latest.event == "stock_changed"
        assert latest.actor_id == account.id
        assert latest.actor_kind is ActorKind.STAFF
    finally:
        session.close()
