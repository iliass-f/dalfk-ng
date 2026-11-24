"""FastAPI application factory.

The factory is the only place routes and cross-cutting instrumentation are
wired. `uvicorn app.main:app` uses the module-level instance; tests call
`create_app()` with explicit settings.
"""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from slowapi.errors import RateLimitExceeded
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response
from starlette.types import Scope

from app import __version__
from app.config import Settings, get_settings
from app.db import session_scope_for
from app.observability import (
    RequestLogMiddleware,
    configure_observability,
)
from app.routers import (
    admin,
    analytics,
    auth,
    health,
    internal,
    orders,
    search,
    suggest,
)
from app.services import notify, parrot
from app.services.media import jobs as media_jobs
from app.services.media.scheduler import create_scheduler
from app.services.ratelimit import SlidingWindowLimiter, UnlimitedLimiter

logger = logging.getLogger(__name__)


class AdminStaticFiles(StaticFiles):
    """Serve the admin SPA build with history fallback.

    The admin is a client-rendered router (Story 2.2): ``/admin/books`` is a
    client route, so a full reload there must return ``index.html`` rather than
    a 404. Asset requests (paths with an extension) that genuinely miss still
    404, so a broken bundle stays visible instead of silently serving HTML.
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404 and "." not in path.rsplit("/", 1)[-1]:
                return await super().get_response("index.html", scope)
            raise


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Start the media runner + monthly audit; stop both cleanly.

    Test settings disable the background machinery: acceptance tests drive the
    pipeline deterministically instead of racing a poller.
    """
    settings: Settings = app.state.settings
    worker_task: asyncio.Task[None] | None = None
    email_task: asyncio.Task[None] | None = None
    push_task: asyncio.Task[None] | None = None
    scheduler = None

    if settings.media_worker_enabled and settings.environment != "test":
        settings.media_root.mkdir(parents=True, exist_ok=True)
        settings.ingest_staging_root.mkdir(parents=True, exist_ok=True)
        with session_scope_for(settings) as session:
            recovered = media_jobs.recover_interrupted_jobs(session)
        if recovered:
            logger.info("requeued %s interrupted media job(s)", recovered)
        worker_task = asyncio.create_task(media_jobs.media_worker_loop(settings))
        logger.info("media ingest worker started (poll %ss)", settings.media_jobs_poll_seconds)

    if (
        settings.media_audit_enabled or settings.order_anonymization_enabled
    ) and settings.environment != "test":
        scheduler = create_scheduler(settings)
        scheduler.start()

    if settings.email_worker_enabled and settings.environment != "test":
        email_task = asyncio.create_task(notify.email_worker_loop(settings))
        logger.info("email worker started (poll %ss)", settings.email_poll_seconds)

    if settings.push_worker_enabled and settings.environment != "test":
        push_task = asyncio.create_task(parrot.push_worker_loop(settings))
        logger.info("push worker started (poll %ss)", settings.push_poll_seconds)

    try:
        yield
    finally:
        await media_jobs.stop_worker_loop(worker_task)
        await notify.stop_worker_loop(email_task)
        await parrot.stop_worker_loop(push_task)
        if scheduler is not None:
            scheduler.shutdown(wait=False)
        observability = getattr(app.state, "observability", None)
        if observability is not None:
            observability.shutdown()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(level=settings.log_level.upper())

    app = FastAPI(
        lifespan=_lifespan,
        title="Dar Al Afak API",
        version=__version__,
        docs_url=None if settings.is_production else "/api/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/api/openapi.json",
    )
    app.state.settings = settings
    # Story 4.2: every request logs a correlation ID/route/latency line and
    # echoes X-Request-ID; OTLP export goes to the self-hosted Victoria plane.
    app.add_middleware(
        RequestLogMiddleware, enabled=settings.request_log_enabled
    )
    observability = configure_observability(app, settings)
    # One window per app instance: tests can reset it without leaking counts
    # into another deployment of the same process. The rehearsal load test
    # (Story 4.5) can disable it explicitly; production never does.
    app.state.search_rate_limiter = (
        SlidingWindowLimiter()
        if settings.search_rate_limit_enabled
        else UnlimitedLimiter()
    )
    # Type-ahead needs a wider window than a committed search (Story 1.16).
    app.state.suggest_rate_limiter = SlidingWindowLimiter(limit=suggest.SUGGEST_RATE_LIMIT)
    # Story 5.5's public checkout: ten orders a minute per IP. A bot cannot
    # reach the ledger faster, and a customer double-tap is well inside it.
    app.state.order_rate_limiter = SlidingWindowLimiter(
        limit=orders.ORDER_RATE_LIMIT,
        window_seconds=orders.ORDER_RATE_WINDOW_SECONDS,
    )
    # Story 5.8's contact taps: a person taps once; a script cannot inflate
    # SC-12's number faster than this window allows.
    app.state.contact_tap_rate_limiter = SlidingWindowLimiter(
        limit=analytics.CONTACT_TAP_LIMIT,
        window_seconds=analytics.CONTACT_TAP_WINDOW_SECONDS,
    )
    app.state.limiter = auth.limiter
    app.add_exception_handler(RateLimitExceeded, auth.rate_limit_handler)

    app.include_router(health.router, prefix="/api")
    # Named staff sign-in (Story 2.1); owner and helper accounts share one
    # endpoint, but only the owner has a password hash.
    app.include_router(auth.router, prefix="/api")
    # Public exact-match search, grouped by legal role.
    app.include_router(search.router, prefix="/api")
    # Public type-ahead suggestions (same normalization, wider rate window).
    app.include_router(suggest.router, prefix="/api")
    # Public one-screen checkout (Story 5.5): the site's only open write.
    app.include_router(orders.router, prefix="/api")
    # Public contact-tap counting for the Gulf welcome mat (Story 5.8).
    app.include_router(analytics.router, prefix="/api")
    # Session-gated admin reads (Story 2.2); the SPA is the only client.
    app.include_router(admin.router, prefix="/api")
    # Read-only window for the builder. Caddy blocks the prefix publicly; the
    # token dependency is the second fence.
    app.include_router(internal.router, prefix="/api")

    # The admin SPA is a static build; deep links fall back to index.html so a
    # refresh on /admin/books never 404s.
    if settings.admin_root.is_dir():
        app.mount(
            "/admin",
            AdminStaticFiles(directory=settings.admin_root, html=True),
            name="admin",
        )

    if settings.otel_enabled:
        if observability.meter_provider is not None:
            FastAPIInstrumentor.instrument_app(
                app,
                excluded_urls="api/health",
                meter_provider=observability.meter_provider,
            )
        else:
            FastAPIInstrumentor.instrument_app(
                app, excluded_urls="api/health"
            )
        logger.info("OpenTelemetry FastAPI instrumentation enabled")

    return app


app = create_app()
