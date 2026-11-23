"""Story 4.3 — the owner's backup status surface.

The screen answers four plain questions in Arabic: when did the last backup
succeed, when is the next run, what did the last restore test prove, and did
anything fail. The numbers come from the backup status file written by the
host's daily/weekly cron — never from a live query against backup archives.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.routers import auth as auth_router
from app.services import backup, staff
from fastapi.testclient import TestClient
from pyotp.totp import TOTP
from sqlalchemy.orm import Session, sessionmaker


def _settings(tmp_path: Path, **updates: Any) -> Settings:
    return get_settings().model_copy(
        update={
            "environment": "test",
            "database_url": f"sqlite:///{tmp_path / 'admin-backup.db'}",
            "media_root": tmp_path / "media",
            "backup_root": tmp_path / "backups",
            "internal_api_token": None,
            "login_rate_limit_enabled": False,
            "backup_timezone": "Africa/Casablanca",
            **updates,
        }
    )


@pytest.fixture
def admin_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings]]:
    settings = _settings(tmp_path)
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)

    auth_router.limiter.reset()
    client = TestClient(create_app(settings), base_url="https://testserver")
    yield client, factory, settings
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


def test_backup_status_requires_a_session(admin_app) -> None:
    client, _, _ = admin_app

    response = client.get("/api/admin/backup-status")

    assert response.status_code == 401


def test_backup_status_is_honest_before_the_first_backup(admin_app) -> None:
    client, factory, _ = admin_app
    _sign_in(client, factory)

    response = client.get("/api/admin/backup-status")

    assert response.status_code == 200
    body = response.json()
    assert body["lastBackup"] is None
    assert body["lastRestoreTest"] is None
    assert body["backupCount"] == 0
    assert body["nextScheduledAt"]
    assert body["retention"] == {"localDays": 7, "offsiteDays": 30}


def test_backup_status_reports_success_restore_test_and_failure(admin_app) -> None:
    client, factory, settings = admin_app
    _sign_in(client, factory)

    backup.run_backup(settings)
    backup.verify_latest_backup(settings)

    body = client.get("/api/admin/backup-status").json()
    assert body["lastBackup"]["ok"] is True
    assert body["lastBackup"]["sizeBytes"] > 0
    assert body["lastRestoreTest"]["ok"] is True
    assert body["lastRestoreTest"]["sampleSize"] >= 0
    assert body["lastFailure"] is None

    # A failed off-site sync must reach the owner's screen with its Arabic
    # sentence intact.
    backup.record_offsite_sync(
        settings,
        ok=False,
        message_ar="تعذّر رفع النسخة إلى OneDrive. تحقّق من الاتصال.",
    )
    body = client.get("/api/admin/backup-status").json()
    assert body["lastOffsiteSync"]["ok"] is False
    assert "OneDrive" in body["lastOffsiteSync"]["messageAr"]
