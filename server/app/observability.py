"""Self-hosted observability (Story 4.2).

One plane, no SaaS: FastAPI instrumentation exports OTLP metrics to
VictoriaMetrics and OTLP logs to VictoriaLogs on the same VPS, and the Grafana
provisioning under ``deploy/grafana`` reads them. This module also owns the
request log line — correlation ID, route, latency, status and the captured
stack — so an error above warning is never silent.

Exporters retry/fail without blocking the app: telemetry is operational
context, never a request-path dependency.
"""

from __future__ import annotations

import json
import logging
import re
import time
import traceback
import uuid
from collections.abc import Iterator
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

from opentelemetry import metrics
from opentelemetry.exporter.otlp.proto.http._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.http.metric_exporter import (
    OTLPMetricExporter,
)
from opentelemetry.metrics import Observation
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app import __version__
from app.config import Settings
from app.services.backup import last_backup_success_timestamp
from app.services.media.health import (
    collect_ingest_health,
    oldest_pending_job_age,
)

logger = logging.getLogger(__name__)

request_logger = logging.getLogger("app.request")
request_id_var: ContextVar[str | None] = ContextVar(
    "dalfk_request_id", default=None
)

# Correlation IDs are opaque and log-safe: no quotes, spaces or newlines.
_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{8,64}$")

EXPORT_TIMEOUT_MILLIS = 5_000


def _header(scope: Scope, name: bytes) -> str | None:
    for key, value in scope.get("headers", []):
        if key.lower() == name:
            return value.decode("latin-1")
    return None


def _response_headers_with_id(
    headers: list[tuple[bytes, bytes]], request_id: str
) -> list[tuple[bytes, bytes]]:
    cleaned = [
        (key, value) for key, value in headers if key.lower() != b"x-request-id"
    ]
    cleaned.append((b"x-request-id", request_id.encode("latin-1")))
    return cleaned


class RequestIdFilter(logging.Filter):
    """Attach the active request ID to every log record emitted in a request."""

    def filter(self, record: logging.LogRecord) -> bool:
        request_id = request_id_var.get()
        if request_id:
            record.request_id = request_id
        return True


def install_request_id_filter() -> None:
    """Make every configured root handler carry the active request ID."""
    root = logging.getLogger()
    for handler in root.handlers:
        if not any(isinstance(item, RequestIdFilter) for item in handler.filters):
            handler.addFilter(RequestIdFilter())


class RequestLogMiddleware:
    """Pure-ASGI request log: ID, route, latency, status, error stack.

    Emitting JSON keeps the VictoriaLogs record self-contained; the OTel
    logging bridge exports it with the Python severity. Health probes stay at
    DEBUG so a 10-second liveness check cannot flood the log store.
    """

    def __init__(self, app: ASGIApp, *, enabled: bool = True) -> None:
        self.app = app
        self.enabled = enabled

    async def __call__(
        self, scope: Scope, receive: Receive, send: Send
    ) -> None:
        if scope["type"] != "http" or not self.enabled:
            await self.app(scope, receive, send)
            return

        incoming = _header(scope, b"x-request-id")
        request_id = (
            incoming
            if incoming and _REQUEST_ID_RE.fullmatch(incoming)
            else uuid.uuid4().hex
        )
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        status = 500
        error: BaseException | None = None

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = int(message["status"])
                message["headers"] = _response_headers_with_id(
                    message.get("headers", []), request_id
                )
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        except Exception as exc:  # noqa: BLE001 - logged and re-raised
            error = exc
            status = 500
            raise
        finally:
            self._emit(scope, status, started, request_id, error)
            request_id_var.reset(token)

    def _emit(
        self,
        scope: Scope,
        status: int,
        started: float,
        request_id: str,
        error: BaseException | None,
    ) -> None:
        path = str(scope.get("path", ""))
        route_obj = scope.get("route")
        route = getattr(route_obj, "path", None) or path
        severity = (
            "error"
            if status >= 500
            else "warning"
            if status >= 400
            else "info"
        )
        payload: dict[str, Any] = {
            "event": "request",
            "request_id": request_id,
            "method": scope.get("method", ""),
            "route": route,
            "path": path,
            "status": status,
            "severity": severity,
            "latency_ms": round((time.perf_counter() - started) * 1000, 2),
            "error_stack": (
                "".join(traceback.format_exception(error)) if error else None
            ),
        }
        message = json.dumps(payload, ensure_ascii=False)
        if path == "/api/health":
            request_logger.debug(message)
        elif severity == "error":
            request_logger.error(message)
        elif severity == "warning":
            request_logger.warning(message)
        else:
            request_logger.info(message)


@dataclass
class Observability:
    """The providers/lifecycle owned by one app instance."""

    meter_provider: MeterProvider | None = None
    logger_provider: LoggerProvider | None = None
    logging_handler: LoggingHandler | None = None

    def shutdown(self) -> None:
        if self.logging_handler is not None:
            logging.getLogger().removeHandler(self.logging_handler)
            self.logging_handler = None
        if self.logger_provider is not None:
            self.logger_provider.shutdown()
            self.logger_provider = None
        if self.meter_provider is not None:
            self.meter_provider.shutdown()
            self.meter_provider = None


def _resource(settings: Settings) -> Resource:
    return Resource.create(
        {
            "service.name": settings.otel_service_name,
            "service.version": __version__,
            "deployment.environment": settings.environment,
        }
    )


def _register_ingest_gauges(provider: MeterProvider, settings: Settings) -> None:
    """Expose the shop's own ingest queue as metrics for Grafana.

    The callbacks read the live database on the exporter's schedule; a failed
    read is logged and yields no observation, never an app crash.
    """
    meter = provider.get_meter("dalfk.ingest", version=__version__)

    def jobs_callback(_options: Any) -> Iterator[Observation]:
        try:
            for value, attributes in collect_ingest_health(settings):
                yield Observation(value, attributes)
        except Exception:  # noqa: BLE001 - telemetry must never break the app
            logger.warning("could not collect ingest job counts", exc_info=True)

    def age_callback(_options: Any) -> Iterator[Observation]:
        try:
            age = oldest_pending_job_age(settings)
        except Exception:  # noqa: BLE001
            logger.warning("could not collect the pending queue age", exc_info=True)
            return
        if age is not None:
            yield Observation(age)

    meter.create_observable_gauge(
        "dalfk.ingest.jobs",
        callbacks=[jobs_callback],
        description="Ingest jobs by lifecycle status",
    )
    meter.create_observable_gauge(
        "dalfk.ingest.oldest_pending_seconds",
        callbacks=[age_callback],
        description="Age of the oldest pending ingest job",
    )


def register_backup_gauge(provider: MeterProvider, settings: Settings) -> None:
    """Expose the last successful backup instant (Story 4.3).

    The Story-4.2 stale-backup alert reads
    ``dalfk_backup_last_success_timestamp_seconds``; before the first backup
    the callback yields nothing, so the rule's ``NoData = OK`` holds until
    there is something real to age.
    """
    meter = provider.get_meter("dalfk.backup", version=__version__)

    def backup_callback(_options: Any) -> Iterator[Observation]:
        try:
            timestamp = last_backup_success_timestamp(settings)
        except Exception:  # noqa: BLE001 - telemetry must never break the app
            logger.warning("could not read the backup status", exc_info=True)
            return
        if timestamp is not None:
            yield Observation(timestamp)

    meter.create_observable_gauge(
        "dalfk.backup.last_success_timestamp_seconds",
        callbacks=[backup_callback],
        description="Epoch seconds of the last successful backup",
    )


def configure_observability(
    app: Any,
    settings: Settings,
    *,
    metric_exporter: Any | None = None,
    log_exporter: Any | None = None,
) -> Observability:
    """Build the OTLP exporters and attach the log bridge to the app.

    Exporters are injectable so tests can prove the endpoints without network.
    Empty endpoints leave export off; request logging still runs.
    """
    obs = Observability()
    app.state.observability = obs
    install_request_id_filter()

    if not settings.otel_enabled:
        return obs

    resource = _resource(settings)

    if settings.otel_metrics_endpoint:
        try:
            exporter = metric_exporter or OTLPMetricExporter(
                endpoint=settings.otel_metrics_endpoint
            )
            reader = PeriodicExportingMetricReader(
                exporter,
                export_interval_millis=settings.otel_export_interval_seconds * 1000,
                export_timeout_millis=EXPORT_TIMEOUT_MILLIS,
            )
            provider = MeterProvider(resource=resource, metric_readers=[reader])
            metrics.set_meter_provider(provider)
            _register_ingest_gauges(provider, settings)
            register_backup_gauge(provider, settings)
            obs.meter_provider = provider
        except Exception:  # noqa: BLE001 - telemetry is never a startup gate
            logger.exception("could not configure OTel metrics export")

    if settings.otel_logs_endpoint:
        try:
            exporter = log_exporter or OTLPLogExporter(
                endpoint=settings.otel_logs_endpoint
            )
            provider = LoggerProvider(resource=resource)
            provider.add_log_record_processor(BatchLogRecordProcessor(exporter))
            handler = LoggingHandler(
                level=logging.NOTSET, logger_provider=provider
            )
            handler._dalfk_otel = True  # type: ignore[attr-defined]
            handler.addFilter(RequestIdFilter())

            root = logging.getLogger()
            for existing in list(root.handlers):
                if getattr(existing, "_dalfk_otel", False):
                    root.removeHandler(existing)
            root.addHandler(handler)

            obs.logger_provider = provider
            obs.logging_handler = handler
        except Exception:  # noqa: BLE001
            logger.exception("could not configure OTel log export")

    return obs
