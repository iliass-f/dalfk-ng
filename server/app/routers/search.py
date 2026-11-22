"""Public legal-structure search (Story 1.9 / FR-6).

``GET /api/search?q=...`` is the runtime surface the static search page calls.
The 60 req/min/IP window is enforced here with a graceful 429 and an Arabic
message — no CAPTCHA and no stack trace. Grouping and FTS live in
:mod:`app.services.search`; this router only validates, throttles and shapes
the response.
"""

from __future__ import annotations

from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse

from app.db import session_scope_for
from app.services import search
from app.services.ratelimit import client_ip

router = APIRouter(prefix="/search", tags=["search"])

RATE_LIMIT_MESSAGE = "طلبات بحث كثيرة. انتظر قليلاً ثم أعد المحاولة."


@router.get("")
def search_catalog(
    request: Request,
    q: str = Query(default="", max_length=200),
) -> JSONResponse:
    limiter = request.app.state.search_rate_limiter
    allowed, retry_after = limiter.hit(
        client_ip(dict(request.headers), request.client.host if request.client else None)
    )
    if not allowed:
        return JSONResponse(
            {"detail": RATE_LIMIT_MESSAGE, "code": "search_rate_limited"},
            status_code=429,
            headers={"Retry-After": str(retry_after)},
        )

    with session_scope_for(request.app.state.settings) as session:
        payload = search.search_catalog(session, q)
    return JSONResponse(payload)
