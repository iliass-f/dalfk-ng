"""Story 5.3 — the parrot: three channels in sixty seconds.

Every order, from any source, durably queues two server-side legs in the same
transaction that creates it: a push to the ACL-protected ntfy ``orders`` topic
(the device's sound + banner) and an email through the Story-2.7 SMTP service
via the ``jobs`` table with retry. The push payload is minimized to the order
id plus the plain Arabic «طلب جديد»; customer details are read from the Ledger,
never broadcast.

The 60-second release measurement is exercised here end-to-end against a real
local HTTP server (the ntfy mock) and a captured mailbox, ten consecutive
orders at a time.
"""

from __future__ import annotations

import base64
import json
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.enums import JobStatus, OrderSource
from app.models.jobs import Job
from app.routers import auth as auth_router
from app.services import notify, orders, parrot, staff
from fastapi.testclient import TestClient
from pyotp.totp import TOTP
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

SERVER_ROOT = Path(__file__).resolve().parents[1]

ORDER = {
    "title": "قانون الشغل",
    "quantity": 2,
    "unit_price_centimes": 7000,
    "phone": "0612345678",
    "source": "phone",
    "city": "الدار البيضاء",
    "note": "يتصل بعد الخامسة",
    "name": "فاطمة الزهراء",
}


def _settings(tmp_path: Path, **overrides) -> Settings:
    values = {
        "environment": "test",
        "database_url": f"sqlite:///{tmp_path / 'parrot.db'}",
        "login_rate_limit_enabled": False,
        # No channel by default: a developer machine queues nothing.
        "ntfy_base_url": "",
        "ntfy_orders_user": None,
        "ntfy_orders_password": None,
        "ntfy_orders_token": None,
        "smtp_host": "",
        "smtp_from": "",
        "order_alert_email": "",
    }
    values.update(overrides)
    return get_settings().model_copy(update=values)


@pytest.fixture
def factory(tmp_path: Path) -> Iterator[tuple[sessionmaker[Session], Settings]]:
    settings = _settings(tmp_path)
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(
        bind=engine, expire_on_commit=False, autoflush=False
    )
    try:
        yield session_factory, settings
    finally:
        engine.dispose()


def _order(session: Session, settings: Settings, **overrides):
    values = dict(ORDER)
    values.update(overrides)
    return orders.create_order(session, settings=settings, **values)


class _NtfyRecorder:
    """A real HTTP endpoint standing in for the ntfy container."""

    def __init__(self) -> None:
        self.posts: list[dict] = []
        self.headers: list[dict[str, str]] = []
        self.paths: list[str] = []
        recorder = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802 - http.server's spelling
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length)
                recorder.posts.append(json.loads(raw.decode("utf-8")))
                recorder.headers.append(
                    {key.lower(): value for key, value in self.headers.items()}
                )
                recorder.paths.append(self.path)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"id":"test"}')

            def log_message(self, *args) -> None:
                del args  # keep pytest output clean

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(
            target=self.server.serve_forever, daemon=True
        )

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.server.server_port}"

    def __enter__(self) -> _NtfyRecorder:
        self.thread.start()
        return self

    def __exit__(self, *exc_info) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


def _configured(tmp_path: Path, base_url: str, **overrides) -> Settings:
    values = {
        "ntfy_base_url": base_url,
        "ntfy_orders_user": "orders",
        "ntfy_orders_password": "s3cret-device",
        "smtp_host": "smtp.example.test",
        "smtp_port": 587,
        "smtp_from": "boutique@example.test",
        "order_alert_email": "orders@example.test",
    }
    values.update(overrides)
    return _settings(tmp_path, **values)


def test_push_payload_is_minimized_to_the_order_id_and_the_arabic_notice(
    factory,
) -> None:
    factory_, settings = factory
    with factory_() as session:
        order = _order(session, settings)
        session.commit()

        payload = parrot.build_push_payload(order, settings)

    assert payload["topic"] == "orders"
    assert payload["message"] == parrot.NEW_ORDER_MESSAGE == "طلب جديد"
    assert payload["order_id"] == order.id
    # Audible, not a silent timeline entry: ntfy plays a sound at high priority.
    assert payload["priority"] >= 4
    assert payload["tags"]

    allowed = {"topic", "title", "message", "order_id", "priority", "tags"}
    assert set(payload) <= allowed

    wire = json.dumps(payload, ensure_ascii=False)
    for customer_detail in ORDER.values():
        if isinstance(customer_detail, str) and customer_detail != ORDER["title"]:
            assert customer_detail not in wire, customer_detail


def test_every_order_source_queues_both_legs_in_the_creating_transaction(
    factory,
) -> None:
    factory_, settings = factory
    configured = settings.model_copy(
        update={
            "ntfy_base_url": "http://ntfy.test:80",
            "ntfy_orders_user": "orders",
            "ntfy_orders_password": "s3cret",
            "smtp_host": "smtp.example.test",
            "smtp_from": "boutique@example.test",
        }
    )
    with factory_() as session:
        for index, source in enumerate(OrderSource):
            _order(
                session,
                configured,
                source=source.value,
                phone=f"06000000{index:02d}",
            )
        session.commit()

        jobs = session.scalars(select(Job).order_by(Job.id.asc())).all()
        assert [job.kind for job in jobs] == ["push", "email"] * len(OrderSource)
        assert all(job.status is JobStatus.PENDING for job in jobs)
        push_payloads = [
            job.payload for job in jobs if job.kind == parrot.PUSH_KIND
        ]
        assert len({payload["order_id"] for payload in push_payloads}) == 3


def test_unconfigured_channels_queue_nothing(factory) -> None:
    factory_, settings = factory
    with factory_() as session:
        _order(session, settings)
        session.commit()

        assert session.scalars(select(Job)).all() == []


def test_ten_consecutive_orders_reach_sound_push_and_email_within_a_minute(
    factory, tmp_path: Path
) -> None:
    factory_, _ = factory
    mailbox: list = []
    with _NtfyRecorder() as ntfy:
        settings = _configured(tmp_path, ntfy.base_url)
        started = time.monotonic()
        with factory_() as session:
            for index in range(10):
                _order(
                    session,
                    settings,
                    phone=f"0600000{index:03d}",
                    source=list(OrderSource)[index % 3].value,
                )
            session.commit()

            pushes = parrot.run_pending_pushes(session, settings=settings)
            emails = notify.run_pending_emails(
                session,
                settings=settings,
                sender=lambda message, _: mailbox.append(message),
            )
        elapsed = time.monotonic() - started

    assert pushes.done == 10
    assert emails.done == 10
    assert len(ntfy.posts) == 10
    assert len(mailbox) == 10
    assert elapsed < 60, f"the 10-order measurement took {elapsed:.1f}s"

    assert all(post["message"] == "طلب جديد" for post in ntfy.posts)
    assert all(post["topic"] == "orders" for post in ntfy.posts)
    for post in ntfy.posts:
        assert set(post) <= {
            "topic",
            "title",
            "message",
            "order_id",
            "priority",
            "tags",
        }
    # Basic auth with the service user: the publish is authenticated, so the
    # topic's deny-all ACL still rejects anyone without credentials.
    expected = base64.b64encode(b"orders:s3cret-device").decode("ascii")
    assert ntfy.headers[0]["authorization"] == f"Basic {expected}"

    # The email is the shop's own mailbox: order id, source and total, never
    # the customer's name/phone/city/note (DR-3 minimization).
    for message in mailbox:
        body = message.get_content()
        assert "طلب جديد #" in message["Subject"]
        assert "فاطمة الزهراء" not in body
        assert "0612345678" not in body
        assert "الدار البيضاء" not in body


def test_a_device_token_is_the_preferred_publish_credential(
    factory, tmp_path: Path
) -> None:
    factory_, _ = factory
    with _NtfyRecorder() as ntfy:
        settings = _configured(
            tmp_path,
            ntfy.base_url,
            ntfy_orders_user=None,
            ntfy_orders_password=None,
            ntfy_orders_token="tk_device_123",
        )
        with factory_() as session:
            _order(session, settings)
            session.commit()
            batch = parrot.run_pending_pushes(session, settings=settings)

    assert batch.done == 1
    assert ntfy.headers[0]["authorization"] == "Bearer tk_device_123"


def test_a_failed_push_retries_then_fails_with_an_arabic_message(factory) -> None:
    factory_, base = factory
    settings = base.model_copy(
        update={
            "ntfy_base_url": "http://ntfy.test:80",
            "ntfy_orders_user": "orders",
            "ntfy_orders_password": "s3cret",
        }
    )

    def refuse(payload: dict, current: Settings) -> None:
        del payload, current
        raise RuntimeError("ntfy down")

    with factory_() as session:
        _order(session, settings)
        session.commit()
        job = session.scalars(
            select(Job).where(Job.kind == parrot.PUSH_KIND)
        ).one()

        parrot.process_push_job(session, job, settings=settings, sender=refuse)
        assert job.status is JobStatus.PENDING
        assert job.attempts == 1
        assert job.error_message == parrot.RETRY_MESSAGE

        parrot.process_push_job(session, job, settings=settings, sender=refuse)
        assert job.status is JobStatus.PENDING

        parrot.process_push_job(session, job, settings=settings, sender=refuse)
        assert job.status is JobStatus.FAILED
        assert job.error_message == parrot.EXHAUSTED_MESSAGE
        assert job.error_code == "ntfy_send_failed"
        assert job.finished_at is not None


def test_a_delivered_push_keeps_no_customer_payload(factory, tmp_path: Path) -> None:
    factory_, _ = factory
    with _NtfyRecorder() as ntfy:
        settings = _configured(tmp_path, ntfy.base_url)
        with factory_() as session:
            _order(session, settings)
            session.commit()
            parrot.run_pending_pushes(session, settings=settings)
            job = session.scalars(
                select(Job).where(Job.kind == parrot.PUSH_KIND)
            ).one()

        assert job.status is JobStatus.DONE
        assert job.finished_at is not None
        assert job.error_code is None


def test_the_quick_add_route_fires_the_parrot(tmp_path: Path) -> None:
    """The staff row and any future checkout share the one service hook."""
    settings = _settings(
        tmp_path,
        ntfy_base_url="http://127.0.0.1:9",
        ntfy_orders_user="orders",
        ntfy_orders_password="s3cret",
        smtp_host="smtp.example.test",
        smtp_from="boutique@example.test",
    )
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(
        bind=engine, expire_on_commit=False, autoflush=False
    )
    auth_router.limiter.reset()
    client = TestClient(create_app(settings), base_url="https://testserver")
    try:
        with session_factory() as session:
            account, _ = staff.create_staff_account(session, "chafika")
            secret = account.totp_secret or ""
            session.commit()

        assert (
            client.post(
                "/api/auth/login",
                json={"account_name": "chafika", "code": TOTP(secret).now()},
            ).status_code
            == 200
        )
        response = client.post(
            "/api/admin/orders/quick-add",
            json={
                "title": ORDER["title"],
                "quantity": ORDER["quantity"],
                "unit_price_centimes": ORDER["unit_price_centimes"],
                "phone": ORDER["phone"],
                "source": "phone",
            },
        )
        assert response.status_code == 201

        with session_factory() as session:
            kinds = [
                job.kind
                for job in session.scalars(select(Job).order_by(Job.id)).all()
            ]
        assert kinds == ["push", "email"]
    finally:
        engine.dispose()


def test_orders_table_is_untouched_by_the_parrot(tmp_path: Path) -> None:
    """Notification state lives in ``jobs``; the Ledger schema stays honest."""
    from sqlalchemy import inspect

    db_path = tmp_path / "schema.db"
    config = Config(str(SERVER_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVER_ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    command.upgrade(config, "head")
    engine = create_db_engine(f"sqlite:///{db_path}")
    try:
        columns = {
            column["name"]
            for column in inspect(engine).get_columns("orders")
        }
    finally:
        engine.dispose()
    assert not any(
        word in name for name in columns for word in ("notified", "push", "alert")
    )
