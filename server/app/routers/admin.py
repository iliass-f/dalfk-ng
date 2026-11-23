"""Session-gated admin API (Story 2.2).

Every route here rides the signed-session dependency from Story 2.1, so an
expired or missing cookie answers 401 with an Arabic plain-language message.
The admin SPA treats that as "go to the login route", never as a stack trace.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from app.db import session_scope_for
from app.routers.auth import current_staff
from app.services import admin_catalog

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(current_staff)],
)


@router.get("/books")
def list_books(
    request: Request,
    q: str | None = Query(default=None, max_length=admin_catalog.MAX_QUERY_LENGTH),
    page: int = Query(default=1, ge=1),
) -> JSONResponse:
    """The admin catalog list — drafts and neutral stock states included."""
    with session_scope_for(request.app.state.settings) as session:
        payload = admin_catalog.books_page(session, query=q, page=page)
    return JSONResponse(payload)
