"""Type-ahead suggestions for the public search field (Story 1.16).

``GET /api/suggest?q=...`` returns the top books and authors using the same
Arabic normalization as ``/api/search``. It is a distinct anti-abuse surface:
typing deserves a wider 300 req/min/IP window than a committed search (60).
The limiter is in-process and keyed by the real client IP (Caddy's last hop).
"""

from __future__ import annotations

from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse

from app.db import session_scope_for
from app.services import search
from app.services.ratelimit import client_ip

router = APIRouter(prefix="/suggest", tags=["search"])

SUGGEST_RATE_LIMIT = 300
RATE_LIMIT_MESSAGE = "اقتراحات كثيرة. انتظر قليلاً ثم تابع الكتابة."


@router.get("")
def suggest_catalog(
    request: Request,
    q: str = Query(default="", max_length=200),
) -> JSONResponse:
    limiter = request.app.state.suggest_rate_limiter
    allowed, retry_after = limiter.hit(
        client_ip(dict(request.headers), request.client.host if request.client else None)
    )
    if not allowed:
        return JSONResponse(
            {"detail": RATE_LIMIT_MESSAGE, "code": "suggest_rate_limited"},
            status_code=429,
            headers={"Retry-After": str(retry_after)},
        )

    with session_scope_for(request.app.state.settings) as session:
        payload = search.suggest_catalog(session, q)
    return JSONResponse(payload)
