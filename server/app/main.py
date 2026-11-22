"""FastAPI application factory.

The factory is the only place routes and cross-cutting instrumentation are
wired. `uvicorn app.main:app` uses the module-level instance; tests call
`create_app()` with explicit settings.
"""

import logging

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from app import __version__
from app.config import Settings, get_settings
from app.routers import health

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(level=settings.log_level.upper())

    app = FastAPI(
        title="Dar Al Afak API",
        version=__version__,
        docs_url=None if settings.is_production else "/api/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/api/openapi.json",
    )
    app.state.settings = settings

    app.include_router(health.router, prefix="/api")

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
