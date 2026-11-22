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

from app import __version__
from app.config import Settings, get_settings
from app.db import session_scope_for
from app.routers import auth, health, internal, search
from app.services.media import jobs as media_jobs
from app.services.media.scheduler import create_scheduler
from app.services.ratelimit import SlidingWindowLimiter

logger = logging.getLogger(__name__)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Start the media runner + monthly audit; stop both cleanly.

    Test settings disable the background machinery: acceptance tests drive the
    pipeline deterministically instead of racing a poller.
    """
    settings: Settings = app.state.settings
    worker_task: asyncio.Task[None] | None = None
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

    if settings.media_audit_enabled and settings.environment != "test":
        scheduler = create_scheduler(settings)
        scheduler.start()

    try:
        yield
    finally:
        await media_jobs.stop_worker_loop(worker_task)
        if scheduler is not None:
            scheduler.shutdown(wait=False)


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
    # One window per app instance: tests can reset it without leaking counts
    # into another deployment of the same process.
    app.state.search_rate_limiter = SlidingWindowLimiter()
    app.state.limiter = auth.limiter
    app.add_exception_handler(RateLimitExceeded, auth.rate_limit_handler)

    app.include_router(health.router, prefix="/api")
    # Named staff sign-in (Story 2.1); owner and helper accounts share one
    # endpoint, but only the owner has a password hash.
    app.include_router(auth.router, prefix="/api")
    # Public exact-match search, grouped by legal role.
    app.include_router(search.router, prefix="/api")
    # Read-only window for the builder. Caddy blocks the prefix publicly; the
    # token dependency is the second fence.
    app.include_router(internal.router, prefix="/api")

    # The admin SPA is a static build mounted behind auth in Story 2.2.
    # Until then the mount is conditional so local API-only runs stay clean.
    if settings.admin_root.is_dir():
        app.mount("/admin", StaticFiles(directory=settings.admin_root, html=True), name="admin")

    if settings.otel_enabled:
        FastAPIInstrumentor.instrument_app(
            app,
            excluded_urls="api/health",
            tracer_provider=None,
        )
        logger.info("OpenTelemetry FastAPI instrumentation enabled")

    return app


app = create_app()
