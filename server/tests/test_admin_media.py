"""Story 2.5 — Scanner Bridge uploads, job visibility and retry (NFR-10)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from app.config import Settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.catalog import Edition
from app.models.change_log import ChangeLog
from app.models.ingest import IngestJob
from app.routers import auth as auth_router
from app.seed import seed_catalog
from app.services import staff
from app.services.media import jobs as media_jobs
from fastapi.testclient import TestClient
from pyotp.totp import TOTP
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker
from tests.media_helpers import cover_image_bytes, media_settings, summary_pdf_bytes


@pytest.fixture
def media_app(
    tmp_path: Path,
) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings]]:
    url = f"sqlite:///{tmp_path / 'media-admin.db'}"
    settings = media_settings(tmp_path).model_copy(
        update={
            "database_url": url,
            "internal_api_token": None,
            "login_rate_limit_enabled": False,
        }
    )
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
    client = TestClient(create_app(settings), base_url="https://testserver")
    yield client, factory, settings
    engine.dispose()


def _sign_in(client: TestClient, factory: sessionmaker[Session]) -> int:
    session = factory()
    try:
        account, _ = staff.create_staff_account(session, "chafika")
        secret = account.totp_secret or ""
        account_id = account.id
        session.commit()
    finally:
        session.close()
    assert (
        client.post(
            "/api/auth/login",
            json={"account_name": "chafika", "code": TOTP(secret).now()},
        ).status_code
        == 200
    )
    return account_id


def _edition_id(factory: sessionmaker[Session]) -> int:
    session = factory()
    try:
        edition_id = session.scalar(
            select(Edition.id).where(Edition.is_current.is_(True)).limit(1)
        )
        assert edition_id is not None
        return int(edition_id)
    finally:
        session.close()


def _process(client: TestClient, factory, settings, job_id: int) -> None:
    session = factory()
    try:
        job = session.get(IngestJob, job_id)
        assert job is not None
        media_jobs.process_job(session, job, settings=settings)
        session.commit()
    finally:
        session.close()


def test_scanner_bridge_requires_a_session(media_app) -> None:
    client, factory, _ = media_app
    edition_id = _edition_id(factory)
    assert client.get(f"/api/admin/editions/{edition_id}/media").status_code == 401
    response = client.post(
        f"/api/admin/editions/{edition_id}/media/cover_front",
        files={"file": ("front.png", cover_image_bytes(), "image/png")},
    )
    assert response.status_code == 401
    assert client.post("/api/admin/ingest/jobs/1/retry").status_code == 401


def test_jacket_upload_runs_the_watermarking_pipeline_and_exposes_a_preview(
    media_app,
) -> None:
    client, factory, settings = media_app
    account_id = _sign_in(client, factory)
    edition_id = _edition_id(factory)

    accepted = client.post(
        f"/api/admin/editions/{edition_id}/media/cover_front",
        files={"file": ("front.png", cover_image_bytes(), "image/png")},
    )
    assert accepted.status_code == 202, accepted.text
    job = accepted.json()
    assert job["media_kind"] == "cover_front"
    assert job["status"] == "pending"
    assert job["attempts"] == 0

    session = factory()
    try:
        queued = session.scalar(
            select(ChangeLog).where(
                ChangeLog.event == "media_ingest_queued",
                ChangeLog.edition_id == edition_id,
            )
        )
        assert queued is not None and queued.actor_id == account_id
    finally:
        session.close()

    # The background runner is disabled in tests; drive the same job once.
    _process(client, factory, settings, job["id"])

    payload = client.get(f"/api/admin/editions/{edition_id}/media").json()
    assert payload["media"]["coverFront"].startswith("/media/")
    assert payload["media"]["summary"] is None
    latest = payload["jobs"][0]
    assert latest["status"] == "done"
    assert latest["watermark_verified"] is True
    assert latest["result"]["primary_url"] == payload["media"]["coverFront"]
    assert latest["can_retry"] is False

    session = factory()
    try:
        edition = session.get(Edition, edition_id)
        assert edition is not None
        assert edition.cover_front_path == payload["media"]["coverFront"]
        ingested = session.scalar(
            select(ChangeLog).where(ChangeLog.event == "media_ingested")
        )
        assert ingested is not None and ingested.actor_id == account_id
    finally:
        session.close()


def test_summary_scan_enters_the_job_queue(media_app) -> None:
    client, factory, _ = media_app
    _sign_in(client, factory)
    edition_id = _edition_id(factory)

    accepted = client.post(
        f"/api/admin/editions/{edition_id}/media/summary",
        files={
            "file": (
                "summary.pdf",
                summary_pdf_bytes(pages=2),
                "application/pdf",
            )
        },
    )
    assert accepted.status_code == 202, accepted.text
    body = accepted.json()
    assert body["media_kind"] == "summary"
    assert body["status"] == "pending"

    payload = client.get(f"/api/admin/editions/{edition_id}/media").json()
    assert payload["jobs"][0]["media_kind"] == "summary"
    assert payload["jobs"][0]["status"] in {"pending", "processing"}


def test_rejected_upload_answers_cause_and_next_step_and_stores_nothing(
    media_app,
) -> None:
    client, factory, _ = media_app
    _sign_in(client, factory)
    edition_id = _edition_id(factory)

    response = client.post(
        f"/api/admin/editions/{edition_id}/media/cover_front",
        files={"file": ("not-a-cover.png", b"this is not an image", "image/png")},
    )
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "unsupported_type"
    assert error["cause_ar"]
    assert error["next_step_ar"]
    assert "Traceback" not in response.text

    session = factory()
    try:
        count = int(
            session.scalar(
                select(func.count(IngestJob.id)).where(
                    IngestJob.edition_id == edition_id
                )
            )
            or 0
        )
        assert count == 0
    finally:
        session.close()


def test_failed_job_can_be_retried_without_reuploading(media_app) -> None:
    client, factory, settings = media_app
    account_id = _sign_in(client, factory)
    edition_id = _edition_id(factory)

    # Valid magic bytes, corrupt image body: passes the submission gate and
    # fails deep in the pipeline, exactly like a damaged phone photo.
    corrupt = b"\xff\xd8\xff" + b"0" * 64
    accepted = client.post(
        f"/api/admin/editions/{edition_id}/media/cover_back",
        files={"file": ("damaged.jpg", corrupt, "image/jpeg")},
    )
    assert accepted.status_code == 202
    job_id = accepted.json()["id"]

    _process(client, factory, settings, job_id)
    payload = client.get(f"/api/admin/editions/{edition_id}/media").json()
    failed = next(item for item in payload["jobs"] if item["id"] == job_id)
    assert failed["status"] == "failed"
    assert failed["can_retry"] is True
    assert failed["error"]["cause_ar"]

    retried = client.post(f"/api/admin/ingest/jobs/{job_id}/retry")
    assert retried.status_code == 200, retried.text
    body = retried.json()
    assert body["status"] == "pending"
    assert body["attempts"] == 1  # retry reuses the staged source, no re-upload

    session = factory()
    try:
        row = session.scalar(
            select(ChangeLog).where(
                ChangeLog.event == "media_ingest_retried",
                ChangeLog.edition_id == edition_id,
            )
        )
        assert row is not None and row.actor_id == account_id
    finally:
        session.close()
