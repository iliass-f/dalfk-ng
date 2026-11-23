"""Staff authentication routes (Story 2.1).

``POST /api/auth/login`` accepts an account name + 6-digit TOTP code; the owner
may additionally send a password (and a code if enrolled). Sessions are signed
cookies with a 12-hour sliding expiry. The endpoint is limited to 5 requests
per minute per IP by slowapi, independently of the per-account 10-failure
lockout handled in the service.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded

from app.db import session_scope_for
from app.models.staff import StaffAccount
from app.services import staff
from app.services.ratelimit import client_ip

LOGIN_RATE_LIMIT = "5/minute"


def _login_key(request: Request) -> str:
    """Per-real-client-IP; a test setting can disable the throttle cleanly."""
    settings = request.app.state.settings
    if not settings.login_rate_limit_enabled:
        # A fresh, collision-proof key per request means the account lockout
        # can be exercised without the IP throttle interfering. Tests only;
        # ``id(request)`` is unsafe here because CPython reuses ids.
        return f"login-rate-limit-disabled-{uuid.uuid4().hex}"
    return client_ip(
        dict(request.headers), request.client.host if request.client else None
    )


limiter = Limiter(key_func=_login_key)


async def rate_limit_handler(request: Request, exc: Exception) -> Response:
    if not isinstance(exc, RateLimitExceeded):
        raise exc
    return JSONResponse(
        {
            "detail": "محاولات دخول كثيرة. انتظر دقيقة ثم أعد المحاولة.",
            "code": "login_rate_limited",
        },
        status_code=429,
        headers={"Retry-After": "60"},
    )


router = APIRouter(prefix="/auth", tags=["auth"])


class LoginBody(BaseModel):
    account_name: str = Field(min_length=1, max_length=80)
    code: str | None = Field(default=None, max_length=16)
    # Owner-only; helper accounts never have a password hash to compare.
    password: str | None = Field(default=None, max_length=200)


class RecoveryRequestBody(BaseModel):
    account_name: str = Field(min_length=1, max_length=80)


class RecoveryConsumeBody(BaseModel):
    token: str = Field(min_length=10, max_length=200)


def _account_payload(account: StaffAccount) -> dict[str, object]:
    return {
        "account_name": account.account_name,
        "can_manage_users": bool(account.can_manage_users),
    }


@router.post("/login")
@limiter.limit(LOGIN_RATE_LIMIT)
def login(request: Request, body: LoginBody) -> JSONResponse:
    settings = request.app.state.settings
    with session_scope_for(settings) as session:
        outcome = staff.authenticate(
            session,
            body.account_name,
            code=body.code,
            password=body.password,
        )
        if outcome.account is None:
            response = JSONResponse(
                {"detail": outcome.message_ar, "code": outcome.error_code},
                status_code=outcome.http_status,
            )
            if outcome.http_status == 423:
                response.headers["Retry-After"] = "300"
            return response

        response = JSONResponse({"account": _account_payload(outcome.account)})
        staff.set_session_cookie(response, outcome.account, settings)
        return response


@router.get("/session")
def session(request: Request) -> JSONResponse:
    settings = request.app.state.settings
    token = request.cookies.get(settings.session_cookie_name)
    payload = staff.read_session(token, settings)
    if payload is None:
        raise HTTPException(status_code=401, detail="يجب تسجيل الدخول أولًا.")

    with session_scope_for(settings) as db:
        account = db.get(StaffAccount, int(payload["account_id"]))
        if account is None or not account.is_active:
            raise HTTPException(status_code=401, detail="انتهت الجلسة. سجّل الدخول من جديد.")
        response = JSONResponse({"account": _account_payload(account)})
        # Sliding expiry: every authenticated check refreshes the cookie.
        staff.set_session_cookie(response, account, settings)
        return response


@router.post("/recovery/request", status_code=202)
@limiter.limit("3/minute")
def request_recovery(request: Request, body: RecoveryRequestBody) -> JSONResponse:
    """Email a single-use owner magic link, always with the same answer.

    Helpers, unknown names and owners without a mailbox all receive the same
    generic sentence: recovery never reveals which accounts exist, and helpers
    recover through a manager-issued QR, not email.
    """
    settings = request.app.state.settings
    with session_scope_for(settings) as session:
        staff.request_owner_recovery(
            session, body.account_name, settings=settings
        )
    return JSONResponse(
        {
            "detail": (
                "إذا كان الحساب مالكًا وبريده مسجّلًا، فسيصل رابط استعادة "
                "صالح لدقائق. تحقّق من بريد دار الأفق."
            )
        },
        status_code=202,
    )


@router.post("/recovery/consume")
def consume_recovery(request: Request, body: RecoveryConsumeBody) -> JSONResponse:
    """Redeem the emailed link once and issue the normal signed session."""
    settings = request.app.state.settings
    with session_scope_for(settings) as session:
        try:
            account = staff.consume_owner_recovery(
                session, body.token, settings=settings
            )
        except staff.StaffError as exc:
            return JSONResponse(
                {"detail": exc.message_ar, "code": exc.code}, status_code=400
            )
        response = JSONResponse({"account": _account_payload(account)})
        staff.set_session_cookie(response, account, settings)
        return response


@router.post("/logout")
def logout(request: Request) -> JSONResponse:
    settings = request.app.state.settings
    response = JSONResponse({"ok": True})
    staff.clear_session_cookie(response, settings)
    return response


def current_staff(request: Request, response: Response) -> StaffAccount:
    """FastAPI dependency for authenticated admin mutations.

    Returns the live account (not a token payload) so every mutation can pass
    ``actor_id=account.id`` into the catalog services and the change log is
    attributed to the person who signed in. The cookie is re-issued here, so
    activity anywhere in the admin slides the 12-hour expiry.
    """
    settings = request.app.state.settings
    payload = staff.read_session(
        request.cookies.get(settings.session_cookie_name), settings
    )
    if payload is None:
        raise HTTPException(status_code=401, detail="يجب تسجيل الدخول أولًا.")
    with session_scope_for(settings) as db:
        account = db.get(StaffAccount, int(payload["account_id"]))
        if account is None or not account.is_active:
            raise HTTPException(status_code=401, detail="انتهت الجلسة. سجّل الدخول من جديد.")
        staff.set_session_cookie(response, account, settings)
        return account
