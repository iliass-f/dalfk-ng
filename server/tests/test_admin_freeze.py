"""Story 3.4 — the admin freeze sentinel."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.routers import auth as auth_router
from app.seed import seed_catalog
from app.services import freeze, staff
from fastapi.testclient import TestClient
from pyotp.totp import TOTP
from sqlalchemy.orm import Session, sessionmaker


def _settings(url: str, freeze_file: Path) -> Settings:
    return get_settings().model_copy(
        update={
            "database_url": url,
            "internal_api_token": None,
            "login_rate_limit_enabled": False,
            "admin_freeze_file": freeze_file,
        }
    )


@pytest.fixture
def freeze_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings, Path]]:
    url = f"sqlite:///{tmp_path / 'freeze.db'}"
    freeze_file = tmp_path / "admin-frozen"
    engine = create_db_engine(url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)

    session = factory()
    try:
        seed_catalog(session)
        staff.create_staff_account(session, "chafika")
        session.commit()
    finally:
        session.close()

    auth_router.limiter.reset()
    settings = _settings(url, freeze_file)
    client = TestClient(create_app(settings), base_url="https://testserver")
    yield client, factory, settings, freeze_file
    engine.dispose()


def _sign_in(client: TestClient, factory: sessionmaker[Session]) -> None:
    session = factory()
    try:
        account = next(
            account for account in staff.list_accounts(session)
            if account.account_name == "chafika"
        )
        secret = account.totp_secret or ""
    finally:
        session.close()
    assert (
        client.post(
            "/api/auth/login",
            json={"account_name": "chafika", "code": TOTP(secret).now()},
        ).status_code
        == 200
    )


def _first_book(client: TestClient) -> tuple[int, dict]:
    item = client.get("/api/admin/books").json()["items"][0]
    detail = client.get(f"/api/admin/books/{item['id']}").json()
    edition = detail["edition"]
    body = {
        "title_ar": detail["titleAr"],
        "title_fr": detail["titleFr"],
        "description": detail["description"],
        "category_id": detail["categoryId"],
        "author_ids": [author["id"] for author in detail["authors"]],
        "attribution_kind": detail["attributionKind"],
        "attribution_name": detail["attributionName"],
        "legal_role": detail["legalRole"],
        "edition": {
            "edition_number": edition["editionNumber"],
            "price_centimes": edition["priceCentimes"],
            "print_date": edition["printDate"],
            "stock_state": edition["stockState"],
            "isbn": edition["isbn"],
            "page_count": edition["pageCount"],
            "width_mm": edition["widthMm"],
            "height_mm": edition["heightMm"],
        },
    }
    return item["id"], body


def test_freeze_blocks_writes_but_not_reads_and_releases_cleanly(freeze_app) -> None:
    client, factory, settings, freeze_file = freeze_app
    _sign_in(client, factory)
    book_id, body = _first_book(client)
    assert client.get("/api/admin/books").status_code == 200

    freeze.freeze(settings, reason="cutover test")
    assert freeze_file.is_file()

    assert client.get("/api/admin/books").status_code == 200
    assert client.get("/api/admin/freeze-status").json()["frozen"] is True

    blocked = client.put(f"/api/admin/books/{book_id}", json=body)
    assert blocked.status_code == 423
    assert "مجمّدة" in blocked.json()["detail"]

    upload = client.post(
        f"/api/admin/editions/{body['edition']['edition_number']}/media/summary",
        files={"file": ("x.pdf", b"%PDF-1.4\n", "application/pdf")},
    )
    assert upload.status_code == 423

    freeze.unfreeze(settings)
    assert not freeze_file.exists()
    assert client.get("/api/admin/freeze-status").json()["frozen"] is False
    assert client.put(f"/api/admin/books/{book_id}", json=body).status_code == 200


def test_freeze_cli_round_trip(tmp_path: Path) -> None:
    freeze_file = tmp_path / "cli-frozen"
    env = {
        **os.environ,
        "DALFK_ENVIRONMENT": "test",
        "DALFK_DATABASE_URL": "sqlite://",
        "DALFK_SECRET_KEY": "test-only-secret-key",
        "DALFK_ADMIN_FREEZE_FILE": str(freeze_file),
    }
    server = Path(__file__).resolve().parents[1]

    def run(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "app.admin_freeze", *args],
            cwd=server,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )

    on = run("on", "--reason", "rehearsal")
    assert on.returncode == 0
    assert json.loads(on.stdout)["frozen"] is True
    status = run("status")
    assert json.loads(status.stdout)["frozen"] is True
    assert json.loads(status.stdout)["reason"] == "rehearsal"
    off = run("off")
    assert json.loads(off.stdout)["frozen"] is False
    assert not freeze_file.exists()
