"""The Gulf welcome mat's contact taps (Story 5.8, FR-25, SC-12).

The page itself is static; a tapped WhatsApp/email link sends one
fire-and-forget event. Only the known page and channel are stored — no
identity, no referrer — and the admin stats surface reads the count with no
schema change. A per-IP window keeps a script from inflating the number.
"""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

from app.db import session_scope_for
from app.services import change_log
from app.services.ratelimit import client_ip

router = APIRouter(prefix="/analytics", tags=["analytics"])

CONTACT_TAP_LIMIT = 30
CONTACT_TAP_WINDOW_SECONDS = 60.0
CONTACT_CHANNELS = {"whatsapp", "email"}
# The page's canonical path is derived here, never trusted from the browser.
CONTACT_PAGES = {"gulf": "/pages/gulf"}

UNKNOWN_MESSAGE = "نوع التواصل غير معروف."
RATE_LIMIT_MESSAGE = "محاولات كثيرة. انتظر قليلًا ثم أعد المحاولة."


class ContactTapBody(BaseModel):
    page: str = "gulf"
    channel: str = ""


@router.post("/contact-tap", status_code=204)
def contact_tap(request: Request, body: ContactTapBody) -> Response:
    """Record one contact tap; no body and no identity comes back."""
    page = body.page.strip()
    channel = body.channel.strip()
    path = CONTACT_PAGES.get(page)
    if path is None or channel not in CONTACT_CHANNELS:
        return JSONResponse(
            {"detail": UNKNOWN_MESSAGE, "code": "unknown_contact_tap"},
            status_code=400,
        )

    limiter = request.app.state.contact_tap_rate_limiter
    allowed, retry_after = limiter.hit(
        client_ip(
            dict(request.headers),
            request.client.host if request.client else None,
        )
    )
    if not allowed:
        return JSONResponse(
            {"detail": RATE_LIMIT_MESSAGE, "code": "contact_tap_rate_limited"},
            status_code=429,
            headers={"Retry-After": str(retry_after)},
        )

    settings = request.app.state.settings
    with session_scope_for(settings) as session:
        change_log.append_analytics(
            session,
            "contact_tap",
            path=path,
            payload={"channel": channel, "page": page},
        )
    return Response(status_code=204)
