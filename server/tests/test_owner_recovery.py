"""Story 2.7 — owner magic link, email retry queue and the SSH fallback."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.change_log import ChangeLog
from app.models.enums import JobStatus
from app.models.jobs import Job
from app.models.staff import StaffAccount
from app.routers import auth as auth_router
from app.services import notify, staff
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
            "email_worker_enabled": False,
            "public_origin": "https://shop.example",
            "smtp_host": "smtp.shop.example",
            "smtp_from": "boutique@shop.example",
            "smtp_port": 587,
            "smtp_username": None,
            "smtp_password": None,
        }
    )


@pytest.fixture
def recovery_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings]]:
    url = f"sqlite:///{tmp_path / 'recovery.db'}"
    engine = create_db_engine(url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)

    session = factory()
    try:
        staff.create_owner(
            session,
            "owner",
            "correct horse battery",
            enroll_totp=True,
            email="owner@shop.example",
        )
        staff.create_staff_account(session, "chafika")
        session.commit()
    finally:
        session.close()

    auth_router.limiter.reset()
    settings = _settings(url)
    client = TestClient(create_app(settings), base_url="https://testserver")
    yield client, factory, settings
    engine.dispose()


def _latest_email_job(factory: sessionmaker[Session]) -> Job:
    session = factory()
    try:
        job = session.scalar(
            select(Job).where(Job.kind == notify.EMAIL_KIND).order_by(Job.id.desc())
        )
        assert job is not None
        return job
    finally:
        session.close()


def _request_link(client: TestClient, name: str = "owner"):
    return client.post(
        "/api/auth/recovery/request", json={"account_name": name}
    )


def _token_from_job(job: Job) -> str:
    text = str((job.payload or {}).get("text", ""))
    match = re.search(r"token=([A-Za-z0-9_-]+)", text)
    assert match is not None, text
    return match.group(1)


class Capture:
    def __init__(self) -> None:
        self.messages: list[object] = []

    def __call__(self, message, settings) -> None:
        del settings
        self.messages.append(message)


def test_magic_link_is_emailed_opens_once_and_restores_the_owner(recovery_app) -> None:
    client, factory, settings = recovery_app

    response = _request_link(client)
    assert response.status_code == 202
    assert "رابط استعادة" in response.json()["detail"]

    job = _latest_email_job(factory)
    assert job.status is JobStatus.PENDING
    assert (job.payload or {})["to"] == "owner@shop.example"

    capture = Capture()
    session = factory()
    try:
        batch = notify.run_pending_emails(
            session, settings=settings, sender=capture
        )
    finally:
        session.close()
    assert batch.processed == 1 and batch.done == 1
    assert capture.messages
    message = capture.messages[0]
    body = message.get_content()  # type: ignore[attr-defined]
    assert "https://shop.example/admin/recover?token=" in body
    assert message["To"] == "owner@shop.example"  # type: ignore[index]

    token = _token_from_job(job)
    consumed = client.post(
        "/api/auth/recovery/consume", json={"token": token}
    )
    assert consumed.status_code == 200, consumed.text
    assert consumed.json()["account"]["account_name"] == "owner"
    assert "Max-Age=43200" in consumed.headers["set-cookie"]
    assert client.get("/api/auth/session").status_code == 200

    # Single use: the same link never works twice.
    again = client.post("/api/auth/recovery/consume", json={"token": token})
    assert again.status_code == 400
    assert again.json()["code"] == "recovery_invalid"


def test_expired_or_unknown_links_are_refused_in_arabic(recovery_app) -> None:
    client, factory, _ = recovery_app
    assert _request_link(client).status_code == 202
    token = _token_from_job(_latest_email_job(factory))

    session = factory()
    try:
        account = session.scalar(
            select(StaffAccount).where(StaffAccount.account_name == "owner")
        )
        assert account is not None
        account.recovery_expires_at = datetime.now(UTC) - timedelta(minutes=1)
        session.commit()
    finally:
        session.close()

    expired = client.post("/api/auth/recovery/consume", json={"token": token})
    assert expired.status_code == 400
    assert expired.json()["code"] == "recovery_expired"
    assert "انتهت صلاحية" in expired.json()["detail"]

    unknown = client.post(
        "/api/auth/recovery/consume", json={"token": "x" * 40}
    )
    assert unknown.status_code == 400
    assert unknown.json()["code"] == "recovery_invalid"
    assert client.get("/api/auth/session").status_code == 401


def test_recovery_request_never_reveals_which_accounts_exist(recovery_app) -> None:
    client, factory, _ = recovery_app

    session = factory()
    try:
        before = int(session.scalar(select(func.count(Job.id))) or 0)
    finally:
        session.close()

    helper = _request_link(client, "chafika")
    unknown = _request_link(client, "nobody")
    assert helper.status_code == unknown.status_code == 202
    assert helper.json() == unknown.json()

    session = factory()
    try:
        after = int(session.scalar(select(func.count(Job.id))) or 0)
    finally:
        session.close()
    # Helpers recover through a manager QR; no email job is queued for them.
    assert after == before


def test_ssh_fallback_resets_the_owner_and_is_logged(recovery_app) -> None:
    client, factory, _ = recovery_app
    assert (
        client.post(
            "/api/auth/login",
            json={"account_name": "owner", "password": "wrong password"},
        ).status_code
        == 401
    )

    session = factory()
    try:
        account = staff.reset_owner_password(
            session, "owner", "new correct horse battery", disable_totp=True
        )
        account_id = account.id
        session.commit()
    finally:
        session.close()

    fresh = client.post(
        "/api/auth/login",
        json={
            "account_name": "owner",
            "password": "new correct horse battery",
        },
    )
    assert fresh.status_code == 200, fresh.text

    session = factory()
    try:
        row = session.scalar(
            select(ChangeLog).where(ChangeLog.event == "owner_credentials_updated")
        )
        assert row is not None
        assert row.payload["account_id"] == account_id
        account = session.get(StaffAccount, account_id)
        assert account is not None
        assert account.totp_secret is None
        assert account.locked_until is None
    finally:
        session.close()


def test_staff_lockout_message_points_to_the_manager_qr(recovery_app) -> None:
    client, factory, _ = recovery_app
    session = factory()
    try:
        secret = session.scalar(
            select(StaffAccount.totp_secret).where(
                StaffAccount.account_name == "chafika"
            )
        )
        assert secret
    finally:
        session.close()

    for _ in range(10):
        assert (
            client.post(
                "/api/auth/login",
                json={"account_name": "chafika", "code": "000000"},
            ).status_code
            == 401
        )
    locked = client.post(
        "/api/auth/login",
        json={"account_name": "chafika", "code": TOTP(secret).now()},
    )
    assert locked.status_code == 423
    detail = locked.json()["detail"]
    assert "الحساب مقفل مؤقتًا" in detail
    assert "إعادة إصدار رمز الدخول" in detail


def test_ssh_script_and_bilingual_runbook_are_in_the_repo() -> None:
    root = Path(__file__).resolve().parents[2]
    script = root / "deploy" / "scripts" / "reset_owner.sh"
    runbook = root / "docs" / "runbooks" / "owner-recovery.md"
    assert script.is_file()
    assert os.access(script, os.X_OK)
    assert "app.reset_owner" in script.read_text(encoding="utf-8")
    assert runbook.is_file()
    text = runbook.read_text(encoding="utf-8")
    assert "reset_owner.sh" in text
    assert "can_manage_users" in text


def test_reset_owner_cli_runs_end_to_end(tmp_path: Path) -> None:
    """The documented one-command fallback, exercised as the operator runs it."""
    server_root = Path(__file__).resolve().parents[1]
    db_path = tmp_path / "cli-reset.db"
    engine = create_db_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    session = factory()
    try:
        staff.create_owner(
            session, "owner", "original strong password", enroll_totp=False
        )
        session.commit()
    finally:
        session.close()
    engine.dispose()

    env = {
        **os.environ,
        "DALFK_ENVIRONMENT": "test",
        "DALFK_DATABASE_URL": f"sqlite:///{db_path}",
        "DALFK_SECRET_KEY": "test-only-secret-key",
    }
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "app.reset_owner",
            "--name",
            "owner",
            "--password",
            "replacement strong password",
            "--disable-totp",
            "--email",
            "owner-recovered@shop.example",
        ],
        cwd=server_root,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert "تمت إعادة تعيين بيانات حساب المالك" in result.stdout

    client = TestClient(
        create_app(_settings(f"sqlite:///{db_path}")),
        base_url="https://testserver",
    )
    old = client.post(
        "/api/auth/login",
        json={"account_name": "owner", "password": "original strong password"},
    )
    assert old.status_code == 401
    new = client.post(
        "/api/auth/login",
        json={"account_name": "owner", "password": "replacement strong password"},
    )
    assert new.status_code == 200, new.text
