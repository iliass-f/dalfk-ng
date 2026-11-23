"""Read-only internal API for the event-triggered builder (Story 1.5).

This router is *never* public: Caddy answers ``/api/internal/*`` with 404
before the proxy rule is considered, and a shared token (``X-Internal-Token``)
guards the endpoints in depth. Only the compose-network builder holds that
token. Every route is a GET that reads the live database through
:mod:`app.services.listing` — the builder writes no SQL of its own.
"""

from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from app.db import session_scope_for
from app.services import listing


def _configured_token(request: Request) -> str | None:
    configured = request.app.state.settings.internal_api_token
    if configured is None:
        return None
    value = configured.get_secret_value()
    return value or None


def require_internal_token(
    request: Request,
    x_internal_token: str | None = Header(default=None, alias="X-Internal-Token"),
) -> None:
    """Reject anything that cannot prove it is the compose-network builder.

    With no token configured (local API-only development, tests) the router
    stays usable; production is expected to set ``DALFK_INTERNAL_API_TOKEN``
    and refuses to serve the internal API without it.
    """
    expected = _configured_token(request)
    if expected is None:
        if request.app.state.settings.environment == "production":
            raise HTTPException(
                status_code=503,
                detail="internal API is not configured on this deployment",
            )
        return
    if not x_internal_token or not secrets.compare_digest(x_internal_token, expected):
        raise HTTPException(status_code=401, detail="invalid internal API token")


router = APIRouter(
    prefix="/internal",
    tags=["internal"],
    dependencies=[Depends(require_internal_token)],
)


def _not_found() -> JSONResponse:
    return JSONResponse({"detail": "not found"}, status_code=404)


@router.get("/catalog")
def get_catalog(
    request: Request,
    page: int = Query(default=1, ge=1),
    stock: str | None = Query(default=None),
    category: str | None = Query(default=None),
    author: str | None = Query(default=None),
) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        if category is not None and listing.category_detail(session, category) is None:
            return _not_found()
        if author is not None and listing.author_detail(session, author) is None:
            return _not_found()
        try:
            payload = listing.listing_page(
                session,
                page=page,
                stock=stock,
                category_slug=category,
                author_slug=author,
            )
        except listing.ListingError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    if page > payload["totalPages"]:
        return _not_found()
    return JSONResponse(payload)


@router.get("/site-assets/{key}")
def get_site_asset(request: Request, key: str) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        payload = listing.site_asset(session, key)
    if payload is None:
        return _not_found()
    return JSONResponse(payload)


@router.get("/categories")
def get_categories(request: Request) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        return JSONResponse({"items": listing.category_index(session)})


@router.get("/categories/{slug}")
def get_category(request: Request, slug: str) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        payload = listing.category_detail(session, slug)
    if payload is None:
        return _not_found()
    return JSONResponse(payload)


@router.get("/authors")
def get_authors(request: Request) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        return JSONResponse({"items": listing.author_index(session)})


@router.get("/authors/{slug}")
def get_author(request: Request, slug: str) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        payload = listing.author_detail(session, slug)
    if payload is None:
        return _not_found()
    return JSONResponse(payload)


@router.get("/books/{slug}")
def get_book(request: Request, slug: str) -> JSONResponse:
    """One public edition page, including its Edition Passport truth."""
    with session_scope_for(request.app.state.settings) as session:
        payload = listing.book_detail(session, slug)
    if payload is None:
        return _not_found()
    return JSONResponse(payload)


@router.get("/sitemap")
def get_sitemap(request: Request) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        return JSONResponse(listing.sitemap_paths(session, with_views=True))


@router.get("/rebuild-state")
def get_rebuild_state(request: Request) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        return JSONResponse(listing.rebuild_state(session))


@router.get("/whats-new")
def get_whats_new(request: Request) -> JSONResponse:
    """The home page's dated shelf, built from the last 30 days of history."""
    with session_scope_for(request.app.state.settings) as session:
        return JSONResponse(listing.whats_new(session))
