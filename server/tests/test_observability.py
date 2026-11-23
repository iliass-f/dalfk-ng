"""Story 4.2 — the self-hosted observability plane.

Two contracts are tested here without touching the network:

* the request log line carries a correlation ID, the route, the latency and the
  stack when a request fails, and the ID is echoed as `X-Request-ID`;
* the OTLP exporters are built against the on-VPS VictoriaMetrics/VictoriaLogs
  endpoints, and the ingest gauges read the shop's own `ingest_jobs` table.
"""

from __future__ import annotations

import json
import logging
import threading
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.enums import IngestStatus, MediaKind
from app.models.ingest import IngestJob
from app.observability import (
    RequestLogMiddleware,
    collect_ingest_health,
    configure_observability,
    oldest_pending_job_age,
)
from fastapi import FastAPI
from fastapi.testclient import TestClient
from opentelemetry.proto.collector.logs.v1.logs_service_pb2 import (
    ExportLogsServiceRequest,
)
from opentelemetry.proto.logs.v1.logs_pb2 import SeverityNumber
from opentelemetry.sdk._logs.export import LogRecordExporter, LogRecordExportResult
from opentelemetry.sdk.metrics.export import MetricExporter, MetricExportResult
from sqlalchemy.orm import sessionmaker


def _settings(**updates: Any) -> Settings:
    base = get_settings().model_copy(
        update={
            "environment": "test",
            "database_url": "sqlite://",
            "otel_enabled": False,
            **updates,
        }
    )
    return base


def _log_app() -> FastAPI:
    # Alembic's in-process config (test_catalog_schema) can disable existing
    # loggers; the app logger must be live for this test's capture.
    logging.getLogger("app.request").disabled = False
    app = FastAPI()

    @app.get("/ok")
    def ok() -> dict[str, bool]:
        return {"ok": True}

    @app.get("/boom")
    def boom() -> dict[str, bool]:
        raise RuntimeError("kaboom")

    app.add_middleware(RequestLogMiddleware)
    return app


def _request_log(caplog: pytest.LogCaptureFixture) -> dict[str, Any]:
    records = [record for record in caplog.records if record.name == "app.request"]
    assert records, "no request log was emitted"
    return json.loads(records[-1].message)


def test_request_log_carries_id_route_latency_and_status(
    caplog: pytest.LogCaptureFixture,
) -> None:
    client = TestClient(_log_app())

    with caplog.at_level(logging.INFO, logger="app.request"):
        response = client.get("/ok", headers={"X-Request-ID": "abc12345"})

    assert response.status_code == 200
    assert response.headers["x-request-id"] == "abc12345"

    payload = _request_log(caplog)
    assert payload["request_id"] == "abc12345"
    assert payload["method"] == "GET"
    assert payload["route"] == "/ok"
    assert payload["status"] == 200
    assert payload["severity"] == "info"
    assert payload["latency_ms"] >= 0
    assert payload["error_stack"] is None


def test_error_requests_log_the_stack_at_error_severity(
    caplog: pytest.LogCaptureFixture,
) -> None:
    client = TestClient(_log_app(), raise_server_exceptions=False)

    with caplog.at_level(logging.INFO, logger="app.request"):
        response = client.get("/boom")

    assert response.status_code == 500
    record = [
        item for item in caplog.records if item.name == "app.request"
    ][-1]
    payload = json.loads(record.message)

    assert record.levelno == logging.ERROR
    assert payload["status"] == 500
    assert payload["severity"] == "error"
    assert "kaboom" in payload["error_stack"]


def test_incoming_request_id_is_validated_against_log_injection() -> None:
    client = TestClient(_log_app())

    response = client.get("/ok", headers={"X-Request-ID": 'bad"\nvalue'})
    generated = response.headers["x-request-id"]

    assert generated != 'bad"\nvalue'
    assert len(generated) == 32  # uuid4().hex


def test_create_app_adds_the_request_id_header() -> None:
    client = TestClient(create_app(_settings()))

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.headers.get("x-request-id")


class _FakeMetricExporter(MetricExporter):
    def __init__(self, **kwargs: Any) -> None:
        super().__init__()
        self.kwargs = kwargs

    def export(
        self, metrics_data: Any, timeout_millis: int = 10_000, **kwargs: Any
    ) -> MetricExportResult:
        return MetricExportResult.SUCCESS

    def force_flush(self, timeout_millis: int = 10_000) -> bool:
        return True

    def shutdown(self, timeout: float = 30_000) -> None:
        return None


class _FakeLogExporter(LogRecordExporter):
    def __init__(self, **kwargs: Any) -> None:
        super().__init__()
        self.kwargs = kwargs

    def export(self, batch: Any) -> LogRecordExportResult:
        return LogRecordExportResult.SUCCESS

    def force_flush(self, timeout_millis: int = 10_000) -> bool:
        return True

    def shutdown(self) -> None:
        return None


def test_otlp_exporters_target_the_on_vps_victoria_services(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import app.observability as observability

    metric_calls: list[dict[str, Any]] = []
    log_calls: list[dict[str, Any]] = []

    def metric_exporter(**kwargs: Any) -> _FakeMetricExporter:
        metric_calls.append(kwargs)
        return _FakeMetricExporter(**kwargs)

    def log_exporter(**kwargs: Any) -> _FakeLogExporter:
        log_calls.append(kwargs)
        return _FakeLogExporter(**kwargs)

    monkeypatch.setattr(observability, "OTLPMetricExporter", metric_exporter)
    monkeypatch.setattr(observability, "OTLPLogExporter", log_exporter)
    # The gauges read the DB on the exporter's schedule; this test is about
    # wiring, so keep them deterministic and offline.
    monkeypatch.setattr(
        observability,
        "collect_ingest_health",
        lambda settings: [(0, {"status": "pending"})],
    )
    monkeypatch.setattr(
        observability, "oldest_pending_job_age", lambda settings: None
    )

    settings = _settings(
        otel_enabled=True,
        otel_metrics_endpoint="http://victoriametrics:8428/opentelemetry/v1/metrics",
        otel_logs_endpoint="http://victorialogs:9428/opentelemetry/v1/logs",
    )
    app = FastAPI()
    obs = configure_observability(app, settings)

    assert metric_calls == [
        {"endpoint": "http://victoriametrics:8428/opentelemetry/v1/metrics"}
    ]
    assert log_calls == [{"endpoint": "http://victorialogs:9428/opentelemetry/v1/logs"}]
    assert app.state.observability is obs
    assert obs.meter_provider is not None
    assert obs.logging_handler is not None
    assert obs.logging_handler in logging.getLogger().handlers

    obs.shutdown()
    assert obs.logging_handler not in logging.getLogger().handlers


def test_observability_is_off_when_no_endpoint_is_configured() -> None:
    app = FastAPI()
    obs = configure_observability(app, _settings(otel_enabled=False))

    assert obs.meter_provider is None
    assert obs.logging_handler is None
    obs.shutdown()  # a harmless no-op


def test_otlp_http_export_reaches_the_victoria_paths(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The real HTTP exporters speak OTLP to /opentelemetry/v1/{logs,metrics}."""
    import app.observability as observability

    monkeypatch.setattr(
        observability,
        "collect_ingest_health",
        lambda settings: [(0, {"status": "pending"})],
    )
    monkeypatch.setattr(
        observability, "oldest_pending_job_age", lambda settings: None
    )

    received: list[tuple[str, bytes]] = []

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            received.append((self.path, body))
            self.send_response(200)
            self.send_header("Content-Type", "application/x-protobuf")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *_args: Any) -> None:
            return None

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]

    settings = _settings(
        otel_enabled=True,
        otel_metrics_endpoint=f"http://127.0.0.1:{port}/opentelemetry/v1/metrics",
        otel_logs_endpoint=f"http://127.0.0.1:{port}/opentelemetry/v1/logs",
    )
    obs = configure_observability(FastAPI(), settings)
    logging.getLogger("app.request").disabled = False
    logging.getLogger("app.request").error("otlp-test-error")

    assert obs.logger_provider is not None
    assert obs.logger_provider.force_flush(5000)
    assert obs.meter_provider is not None
    assert obs.meter_provider.force_flush(5000)

    obs.shutdown()
    server.shutdown()
    server.server_close()

    paths = {path for path, _body in received}
    assert "/opentelemetry/v1/logs" in paths
    assert "/opentelemetry/v1/metrics" in paths

    log_body = next(
        body for path, body in received if path.endswith("/v1/logs")
    )
    request = ExportLogsServiceRequest()
    request.ParseFromString(log_body)
    records = [
        record
        for resource in request.resource_logs
        for scope in resource.scope_logs
        for record in scope.log_records
    ]
    error_records = [
        record
        for record in records
        if "otlp-test-error" in record.body.string_value
    ]
    assert error_records, "the error log was not exported"
    assert (
        error_records[0].severity_number
        >= SeverityNumber.SEVERITY_NUMBER_ERROR
    )


def _ingest_settings(tmp_path: Path, **updates: Any) -> Settings:
    return _settings(
        database_url=f"sqlite:///{tmp_path / 'observability.db'}",
        **updates,
    )


def _add_jobs(settings: Settings, statuses: list[IngestStatus]) -> None:
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    session = factory()
    try:
        for index, status in enumerate(statuses):
            session.add(
                IngestJob(
                    media_kind=MediaKind.COVER_FRONT,
                    status=status,
                    source_filename=f"cover-{index}.jpg",
                    source_size_bytes=100,
                    attempts=0,
                    max_attempts=3,
                    created_at=datetime.now(UTC),
                )
            )
        session.commit()
    finally:
        session.close()
    engine.dispose()


def test_ingest_health_reports_every_status_including_zero(
    tmp_path: Path,
) -> None:
    settings = _ingest_settings(tmp_path)
    _add_jobs(
        settings,
        [
            IngestStatus.PENDING,
            IngestStatus.PENDING,
            IngestStatus.FAILED,
            IngestStatus.DONE,
        ],
    )

    observations = collect_ingest_health(settings)
    counts = {attributes["status"]: value for value, attributes in observations}

    assert counts == {
        "pending": 2,
        "processing": 0,
        "done": 1,
        "failed": 1,
    }


def test_oldest_pending_job_age_is_none_only_when_the_queue_is_empty(
    tmp_path: Path,
) -> None:
    settings = _ingest_settings(tmp_path)
    _add_jobs(settings, [])

    assert oldest_pending_job_age(settings) is None

    engine = create_db_engine(settings.database_url)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    session = factory()
    try:
        session.add(
            IngestJob(
                media_kind=MediaKind.COVER_FRONT,
                status=IngestStatus.PENDING,
                source_filename="old.jpg",
                source_size_bytes=100,
                attempts=0,
                max_attempts=3,
                created_at=datetime.now(UTC) - timedelta(minutes=10),
            )
        )
        session.commit()
    finally:
        session.close()
    engine.dispose()

    age = oldest_pending_job_age(settings)
    assert age is not None
    assert age >= 9 * 60


def test_settings_document_the_otlp_endpoints() -> None:
    settings = get_settings()

    assert hasattr(settings, "otel_metrics_endpoint")
    assert hasattr(settings, "otel_logs_endpoint")
    assert settings.otel_service_name
