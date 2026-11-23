"""Story 2.6 — the manager flag is the only account-management gate."""

from __future__ import annotations

import base64
from collections.abc import Iterator
from pathlib import Path

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.change_log import ChangeLog
from app.models.staff import StaffAccount
from app.routers import auth as auth_router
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
def accounts_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session]]]:
    url = f"sqlite:///{tmp_path / 'accounts.db'}"
    engine = create_db_engine(url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)

    session = factory()
    try:
        staff.create_staff_account(
            session, "boss", can_manage_users=True
        )
        staff.create_staff_account(session, "chafika")
        session.commit()
    finally:
        session.close()

    auth_router.limiter.reset()
    client = TestClient(create_app(_settings(url)), base_url="https://testserver")
    yield client, factory
    engine.dispose()


def _secret(factory: sessionmaker[Session], name: str) -> str:
    session = factory()
    try:
        account = session.scalar(
            select(StaffAccount).where(StaffAccount.account_name == name)
        )
        assert account is not None and account.totp_secret
        return account.totp_secret
    finally:
        session.close()


def _login(client: TestClient, name: str, secret: str):
    return client.post(
        "/api/auth/login",
        json={"account_name": name, "code": TOTP(secret).now()},
    )


def _assert_logged(
    factory: sessionmaker[Session], event: str, *, actor_id: int
) -> None:
    session = factory()
    try:
        row = session.scalar(
            select(ChangeLog)
            .where(ChangeLog.event == event)
            .order_by(ChangeLog.id.desc())
            .limit(1)
        )
        assert row is not None, f"missing {event}"
        assert row.actor_id == actor_id
    finally:
        session.close()


def test_helper_accounts_get_an_arabic_403_on_every_manager_route(accounts_app) -> None:
    client, factory = accounts_app
    helper_secret = _secret(factory, "chafika")
    assert _login(client, "chafika", helper_secret).status_code == 200

    listed = client.get("/api/admin/accounts")
    assert listed.status_code == 403
    assert listed.json()["detail"] == "إدارة الحسابات متاحة للمديرين فقط."

    created = client.post("/api/admin/accounts", json={"account_name": "nadia"})
    assert created.status_code == 403
    assert client.post("/api/admin/accounts/1/deactivate").status_code == 403
    assert client.post("/api/admin/accounts/1/reissue-totp").status_code == 403


def test_manager_creates_a_totp_only_helper_with_a_qr_and_attribution(
    accounts_app,
) -> None:
    client, factory = accounts_app
    manager_secret = _secret(factory, "boss")
    assert _login(client, "boss", manager_secret).status_code == 200

    response = client.post("/api/admin/accounts", json={"account_name": "nadia"})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["account"]["accountName"] == "nadia"
    assert body["account"]["canManageUsers"] is False
    assert body["account"]["isActive"] is True
    assert body["qr"].startswith("data:image/png;base64,")
    png = base64.b64decode(body["qr"].split(",", 1)[1])
    assert png.startswith(b"\x89PNG\r\n\x1a\n")

    session = factory()
    try:
        row = session.scalar(
            select(StaffAccount).where(StaffAccount.account_name == "nadia")
        )
        assert row is not None
        assert row.password_hash is None
        assert row.can_manage_users is False
        nadia_secret = row.totp_secret or ""
        manager_id = int(
            session.scalar(
                select(StaffAccount.id).where(StaffAccount.account_name == "boss")
            )
            or 0
        )
    finally:
        session.close()
    _assert_logged(factory, "user_created", actor_id=manager_id)

    # The helper signs in with name + code and holds the same working
    # permissions as anyone else — minus the naming flag.
    helper_client = TestClient(client.app, base_url="https://testserver")
    assert _login(helper_client, "nadia", nadia_secret).status_code == 200
    assert helper_client.get("/api/admin/books").status_code == 200
    assert helper_client.get("/api/admin/accounts").status_code == 403


def test_reissuing_totp_invalidates_the_lost_phone_and_is_logged(accounts_app) -> None:
    client, factory = accounts_app
    manager_secret = _secret(factory, "boss")
    assert _login(client, "boss", manager_secret).status_code == 200
    old_secret = _secret(factory, "chafika")

    session = factory()
    try:
        target_id = int(
            session.scalar(
                select(StaffAccount.id).where(
                    StaffAccount.account_name == "chafika"
                )
            )
            or 0
        )
    finally:
        session.close()

    response = client.post(f"/api/admin/accounts/{target_id}/reissue-totp")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["qr"].startswith("data:image/png;base64,")
    assert body["account"]["hasTotp"] is True

    new_secret = _secret(factory, "chafika")
    assert new_secret != old_secret

    stale = TestClient(client.app, base_url="https://testserver")
    assert _login(stale, "chafika", old_secret).status_code == 401
    fresh = TestClient(client.app, base_url="https://testserver")
    assert _login(fresh, "chafika", new_secret).status_code == 200

    session = factory()
    try:
        manager_id = int(
            session.scalar(
                select(StaffAccount.id).where(StaffAccount.account_name == "boss")
            )
            or 0
        )
    finally:
        session.close()
    _assert_logged(factory, "totp_re_issued", actor_id=manager_id)


def test_deactivation_kills_the_existing_session_and_blocks_sign_in(
    accounts_app,
) -> None:
    client, factory = accounts_app
    manager_secret = _secret(factory, "boss")
    helper_secret = _secret(factory, "chafika")

    helper_client = TestClient(client.app, base_url="https://testserver")
    assert _login(helper_client, "chafika", helper_secret).status_code == 200
    assert helper_client.get("/api/auth/session").status_code == 200

    assert _login(client, "boss", manager_secret).status_code == 200
    session = factory()
    try:
        target_id = int(
            session.scalar(
                select(StaffAccount.id).where(
                    StaffAccount.account_name == "chafika"
                )
            )
            or 0
        )
    finally:
        session.close()

    response = client.post(f"/api/admin/accounts/{target_id}/deactivate")
    assert response.status_code == 200, response.text
    assert response.json()["isActive"] is False

    # The already-signed-in phone loses access on its very next request.
    assert helper_client.get("/api/auth/session").status_code == 401
    assert (
        _login(
            TestClient(client.app, base_url="https://testserver"),
            "chafika",
            helper_secret,
        ).status_code
        == 403
    )

    session = factory()
    try:
        manager_id = int(
            session.scalar(
                select(StaffAccount.id).where(StaffAccount.account_name == "boss")
            )
            or 0
        )
    finally:
        session.close()
    _assert_logged(factory, "user_deactivated", actor_id=manager_id)

    # A manager cannot lock themselves out of the only flag they hold.
    self_block = client.post(f"/api/admin/accounts/{manager_id}/deactivate")
    assert self_block.status_code == 400
    assert self_block.json()["code"] == "cannot_deactivate_self"


def test_duplicate_helper_name_answers_beneath_the_field(accounts_app) -> None:
    client, factory = accounts_app
    manager_secret = _secret(factory, "boss")
    assert _login(client, "boss", manager_secret).status_code == 200

    response = client.post("/api/admin/accounts", json={"account_name": "chafika"})
    assert response.status_code == 400
    payload = response.json()
    assert payload["code"] == "name_taken"
    assert payload["fields"]["account_name"]
    assert "مستخدم" in payload["fields"]["account_name"]
