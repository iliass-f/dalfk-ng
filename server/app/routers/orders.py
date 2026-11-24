"""The public one-screen checkout (Story 5.5, FR-18).

``POST /api/orders`` is the only unauthenticated write on the site. It trusts
nothing from the browser: the service resolves every slug to a published,
orderable edition and prices the order from the catalog. Abuse is handled with
a honeypot and a 10-orders/min/IP window (a graceful Arabic 429) — never a
CAPTCHA, never a stack trace.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.db import session_scope_for
from app.services import orders
from app.services.ratelimit import client_ip

router = APIRouter(prefix="/orders", tags=["orders"])

ORDER_RATE_LIMIT = 10
ORDER_RATE_WINDOW_SECONDS = 60.0
RATE_LIMIT_MESSAGE = (
    "تلقّينا طلبات كثيرة من هذا الجهاز. انتظر دقيقة ثم أعد المحاولة."
)


class PublicOrderLine(BaseModel):
    slug: str = ""
    quantity: int = 1


class PublicOrderBody(BaseModel):
    name: str = ""
    phone: str = ""
    city: str = ""
    note: str | None = None
    items: list[PublicOrderLine] = Field(default_factory=list)
    # The honeypot: a real visitor never sees or fills this field.
    website: str = ""


@router.post("", status_code=201)
def create_public_order(
    request: Request, body: PublicOrderBody
) -> JSONResponse:
    """Create a web order from the cart; the server computes the total."""
    limiter = request.app.state.order_rate_limiter
    allowed, retry_after = limiter.hit(
        client_ip(
            dict(request.headers),
            request.client.host if request.client else None,
        )
    )
    if not allowed:
        return JSONResponse(
            {"detail": RATE_LIMIT_MESSAGE, "code": "order_rate_limited"},
            status_code=429,
            headers={"Retry-After": str(retry_after)},
        )

    # A bot that fills the hidden field gets a success-shaped answer and no
    # ledger row: silently discarded, never an explanation to learn from.
    if body.website.strip():
        return JSONResponse({"status": "discarded"}, status_code=201)

    settings = request.app.state.settings
    lines: list[dict[str, Any]] = [
        line.model_dump() for line in body.items
    ]
    with session_scope_for(settings) as session:
        try:
            order = orders.create_web_order(
                session,
                name=body.name,
                phone=body.phone,
                city=body.city,
                note=body.note,
                lines=lines,
                settings=settings,
            )
        except orders.OrderError as exc:
            session.rollback()
            return JSONResponse(
                {
                    "detail": exc.message_ar,
                    "code": exc.code,
                    "fields": {exc.field: exc.message_ar} if exc.field else {},
                },
                status_code=400,
            )
        return JSONResponse(orders.web_order_response(order), status_code=201)
