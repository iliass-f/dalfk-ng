"""Named staff accounts, TOTP sign-in and signed sessions (Story 2.1 / FR-13).

One row per person; no roles/permissions machinery. Helpers sign in with their
account name and a 6-digit code from Google Authenticator. The owner is the
only account with an Argon2id password hash (set by the bootstrap script) and
may optionally enroll TOTP too. Sessions are itsdangerous-signed cookies — not
JWTs — with a 12-hour sliding expiry, HttpOnly, Secure and SameSite=Strict.

Ten consecutive failures on one account lock it for five minutes. That lock is
per-account and independent of the endpoint's 5/min/IP slowapi limit.
"""

from __future__ import annotations

import base64
import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from io import BytesIO
from typing import Any

import pyotp
import qrcode
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from pyotp.totp import TOTP
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette.responses import Response

from app.config import Settings
from app.models.staff import StaffAccount
from app.services import change_log, notify

MAX_FAILED_ATTEMPTS = 10
LOCKOUT_MINUTES = 5
TOTP_ISSUER = "دار الأفق"
SESSION_SALT = "dalfk-staff-session-v1"

_password_hasher = PasswordHasher()


class StaffError(Exception):
    """A rejected account action, carrying the Arabic message for staff.

    ``field`` names the form control for the manager screen (Story 2.6), so a
    duplicate or empty account name renders beneath the input rather than in a
    distant banner. Non-form callers leave it None.
    """

    def __init__(
        self, message_ar: str, *, code: str, field: str | None = None
    ) -> None:
        super().__init__(message_ar)
        self.message_ar = message_ar
        self.code = code
        self.field = field


@dataclass(frozen=True)
class LoginOutcome:
    account: StaffAccount | None
    error_code: str | None = None
    message_ar: str | None = None
    http_status: int = 200


def normalize_account_name(value: str) -> str:
    return value.strip().lower()


def _now(now: datetime | None = None) -> datetime:
    return now or datetime.now(UTC)


def _aware(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value
    return datetime.combine(value.date(), value.time(), tzinfo=UTC)


def _qr_png_bytes(uri: str) -> bytes:
    image = qrcode.make(uri)
    buffer = BytesIO()
    image.get_image().save(buffer, "PNG")
    return buffer.getvalue()


def provisioning_uri(account_name: str, secret: str) -> str:
    return TOTP(secret).provisioning_uri(
        name=account_name, issuer_name=TOTP_ISSUER
    )


def qr_data_url(account_name: str, secret: str) -> str:
    payload = base64.b64encode(_qr_png_bytes(provisioning_uri(account_name, secret)))
    return f"data:image/png;base64,{payload.decode('ascii')}"


def create_staff_account(
    session: Session,
    account_name: str,
    *,
    can_manage_users: bool = False,
    actor_id: int | None = None,
) -> tuple[StaffAccount, str]:
    """Create a TOTP-only helper account and its enrollment QR.

    No staff password exists to set — the function has no password parameter,
    and the schema's ``password_hash`` stays NULL. The secret is fresh per
    account; the caller shows the QR once.
    """
    name = normalize_account_name(account_name)
    if not name:
        raise StaffError(
            "اسم الحساب مطلوب. أدخل اسمًا واضحًا.",
            code="name_required",
            field="account_name",
        )
    if len(name) > 80:
        raise StaffError(
            "اسم الحساب طويل جدًا. اختصره إلى 80 حرفًا أو أقل.",
            code="name_too_long",
            field="account_name",
        )
    if session.scalar(select(StaffAccount.id).where(StaffAccount.account_name == name)):
        raise StaffError(
            "اسم الحساب مستخدم بالفعل. اختر اسمًا آخر.",
            code="name_taken",
            field="account_name",
        )

    secret = pyotp.random_base32()
    account = StaffAccount(
        account_name=name,
        totp_secret=secret,
        password_hash=None,
        can_manage_users=can_manage_users,
        is_active=True,
    )
    session.add(account)
    session.flush()
    change_log.append(
        session,
        "user_created",
        actor_id=actor_id,
        payload={
            "account_id": account.id,
            "can_manage_users": can_manage_users,
        },
    )
    return account, qr_data_url(name, secret)


def list_accounts(session: Session) -> list[StaffAccount]:
    """The manager roster, alphabetical — one flag, no roles tree."""
    return list(
        session.scalars(
            select(StaffAccount).order_by(
                StaffAccount.account_name.asc(), StaffAccount.id.asc()
            )
        ).all()
    )


def deactivate_account(
    session: Session,
    account: StaffAccount,
    *,
    actor_id: int | None = None,
) -> StaffAccount:
    """Turn off a helper's access immediately and keep it on the record.

    ``current_staff`` re-reads ``is_active`` on every request, so an existing
    signed cookie stops working at the next call — deactivation is not a
    delayed promise. The acting manager loses neither their own access nor the
    ability to sign in (no self-lockout).
    """
    if account.id is None:
        raise StaffError(
            "لم يُحفظ الحساب بعد. أعد المحاولة.", code="account_not_persisted"
        )
    if actor_id is not None and account.id == actor_id:
        raise StaffError(
            "لا يمكنك إيقاف حسابك أنت. اطلب من مدير آخر إن لزم.",
            code="cannot_deactivate_self",
        )
    if not account.is_active:
        return account

    if account.can_manage_users:
        active_managers = int(
            session.scalar(
                select(func.count(StaffAccount.id)).where(
                    StaffAccount.can_manage_users.is_(True),
                    StaffAccount.is_active.is_(True),
                )
            )
            or 0
        )
        if active_managers <= 1:
            raise StaffError(
                "لا يمكن إيقاف آخر حساب مدير نشط. أضف مديرًا آخر أولًا.",
                code="last_manager",
            )

    account.is_active = False
    account.failed_attempts = 0
    account.locked_until = None
    session.flush()
    change_log.append(
        session,
        "user_deactivated",
        actor_id=actor_id,
        payload={
            "account_id": account.id,
            "account_name": account.account_name,
        },
    )
    return account


def reissue_totp(
    session: Session,
    account: StaffAccount,
    *,
    actor_id: int | None = None,
) -> str:
    """Replace an account's TOTP secret and return a fresh enrollment QR.

    The old six-digit codes stop verifying because the secret they were derived
    from no longer exists; the lost phone's authenticator is worthless. A lock
    or failure streak is cleared at the same moment, so the new phone can sign
    in immediately. The action is logged with the acting manager.
    """
    if account.id is None:
        raise StaffError(
            "لم يُحفظ الحساب بعد. أعد المحاولة.", code="account_not_persisted"
        )

    secret = pyotp.random_base32()
    account.totp_secret = secret
    account.failed_attempts = 0
    account.locked_until = None
    session.flush()
    change_log.append(
        session,
        "totp_re_issued",
        actor_id=actor_id,
        payload={
            "account_id": account.id,
            "account_name": account.account_name,
        },
    )
    return qr_data_url(account.account_name, secret)


def _hash_recovery_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def request_owner_recovery(
    session: Session, account_name: str, *, settings: Settings
) -> bool:
    """Issue a single-use magic link if the name belongs to a recoverable owner.

    Returns False for every other case (helper, inactive, no mailbox, unknown
    name) so the endpoint answers one generic Arabic sentence — recovery must
    never become an account-enumeration oracle. The link's hash and expiry live
    on the account row; the emailed token is never stored in plain text.
    """
    account = session.scalar(
        select(StaffAccount).where(
            StaffAccount.account_name == normalize_account_name(account_name)
        )
    )
    if (
        account is None
        or not account.is_active
        or account.password_hash is None
        or not account.email
    ):
        return False

    token = secrets.token_urlsafe(32)
    account.recovery_token_hash = _hash_recovery_token(token)
    account.recovery_expires_at = _now() + timedelta(
        seconds=max(60, settings.recovery_link_ttl_seconds)
    )
    session.flush()

    link = f"{settings.public_origin.rstrip('/')}/admin/recover?token={token}"
    minutes = max(1, settings.recovery_link_ttl_seconds // 60)
    notify.queue_email(
        session,
        to=account.email,
        subject="استعادة الدخول إلى إدارة دار الأفق",
        text=(
            "مرحبًا،\n\n"
            "طُلب رابط لاستعادة الدخول إلى إدارة دار الأفق.\n"
            f"افتح هذا الرابط خلال {minutes} دقيقة:\n\n"
            f"{link}\n\n"
            "الرابط يعمل مرة واحدة فقط. إن لم تطلب الاستعادة، تجاهل هذه الرسالة."
        ),
    )
    return True


def consume_owner_recovery(
    session: Session, token: str, *, settings: Settings
) -> StaffAccount:
    """Redeem a magic link exactly once, restoring the owner's access."""
    del settings  # expiry is stored on the row; kept for a symmetric signature
    hashed = _hash_recovery_token(token.strip())
    account = session.scalar(
        select(StaffAccount).where(StaffAccount.recovery_token_hash == hashed)
    )
    if account is None or not account.is_active or account.password_hash is None:
        raise StaffError(
            "رابط الاستعادة غير صالح أو استُخدم من قبل. اطلب رابطًا جديدًا.",
            code="recovery_invalid",
        )
    expires = account.recovery_expires_at
    if expires is None or _aware(expires) <= _now():
        account.recovery_token_hash = None
        account.recovery_expires_at = None
        session.flush()
        raise StaffError(
            "انتهت صلاحية رابط الاستعادة. اطلب رابطًا جديدًا من شاشة الدخول.",
            code="recovery_expired",
        )

    account.recovery_token_hash = None
    account.recovery_expires_at = None
    account.failed_attempts = 0
    account.locked_until = None
    account.last_login_at = _now()
    session.flush()
    return account


def reset_owner_password(
    session: Session,
    account_name: str,
    password: str,
    *,
    disable_totp: bool = False,
    actor_id: int | None = None,
) -> StaffAccount:
    """The documented SSH fallback: reset the owner account in one command."""
    account = session.scalar(
        select(StaffAccount).where(
            StaffAccount.account_name == normalize_account_name(account_name)
        )
    )
    if account is None:
        raise StaffError(
            "لا يوجد حساب بهذا الاسم. تحقّق من اسم حساب المالك.",
            code="account_not_found",
        )
    if len(password) < 10:
        raise StaffError(
            "كلمة المرور يجب أن تكون عشرة أحرف على الأقل.",
            code="password_too_short",
        )

    account.password_hash = _password_hasher.hash(password)
    account.is_active = True
    account.failed_attempts = 0
    account.locked_until = None
    account.recovery_token_hash = None
    account.recovery_expires_at = None
    if disable_totp:
        account.totp_secret = None
    session.flush()
    change_log.append(
        session,
        "owner_credentials_updated",
        actor_id=actor_id,
        payload={
            "account_id": account.id,
            "account_name": account.account_name,
            "totp_disabled": disable_totp,
        },
    )
    return account


def create_owner(
    session: Session,
    account_name: str,
    password: str,
    *,
    enroll_totp: bool = False,
    email: str | None = None,
) -> tuple[StaffAccount, str | None, str | None]:
    """Bootstrap the owner once on a fresh deployment.

    Returns ``(account, totp_secret, qr_data_url)``; the secret/QR are None when
    TOTP enrollment was not requested.
    """
    name = normalize_account_name(account_name)
    if not name:
        raise StaffError("اسم حساب المالك مطلوب.", code="name_required")
    if len(password) < 10:
        raise StaffError(
            "كلمة مرور المالك يجب أن تكون عشرة أحرف على الأقل.",
            code="password_too_short",
        )
    if session.scalar(select(StaffAccount.id).where(StaffAccount.account_name == name)):
        raise StaffError(
            "يوجد حساب بهذا الاسم بالفعل. لا تعِد تهيئة المالك على قاعدة قائمة.",
            code="owner_exists",
        )

    secret = pyotp.random_base32() if enroll_totp else None
    account = StaffAccount(
        account_name=name,
        totp_secret=secret,
        password_hash=_password_hasher.hash(password),
        can_manage_users=True,
        is_active=True,
        email=email.strip() if email and email.strip() else None,
    )
    session.add(account)
    session.flush()
    change_log.append(
        session,
        "user_created",
        actor_id=None,
        payload={"account_id": account.id, "owner": True, "totp_enrolled": enroll_totp},
    )
    return account, secret, (qr_data_url(name, secret) if secret else None)


def verify_password(account: StaffAccount, password: str | None) -> bool:
    if not account.password_hash or not password:
        return False
    try:
        return _password_hasher.verify(account.password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def _verify_totp(account: StaffAccount, code: str | None) -> bool:
    if not account.totp_secret or not code:
        return False
    normalized = "".join(code.split())
    if len(normalized) != 6 or not normalized.isdigit():
        return False
    return bool(TOTP(account.totp_secret).verify(normalized, valid_window=1))


def _register_failure(account: StaffAccount, now: datetime) -> None:
    account.failed_attempts = (account.failed_attempts or 0) + 1
    if account.failed_attempts >= MAX_FAILED_ATTEMPTS:
        account.failed_attempts = 0
        account.locked_until = now + timedelta(minutes=LOCKOUT_MINUTES)


def authenticate(
    session: Session,
    account_name: str,
    *,
    code: str | None = None,
    password: str | None = None,
    now: datetime | None = None,
) -> LoginOutcome:
    """Verify credentials without raising, so failure counters can commit.

    The caller commits every outcome; the returned ``http_status`` maps the
    Arabic message to 401/403/423.
    """
    moment = _now(now)
    account = session.scalar(
        select(StaffAccount).where(
            StaffAccount.account_name == normalize_account_name(account_name)
        )
    )
    if account is None:
        return LoginOutcome(
            None,
            "invalid_credentials",
            "اسم الحساب أو رمز التحقق غير صحيح.",
            401,
        )
    if not account.is_active:
        return LoginOutcome(
            None,
            "account_inactive",
            "هذا الحساب غير مفعّل. اطلب من المدير إعادة تفعيله.",
            403,
        )
    if account.locked_until is not None and _aware(account.locked_until) > moment:
        return LoginOutcome(
            None,
            "account_locked",
            "الحساب مقفل مؤقتًا لمدة خمس دقائق. إن فقدت هاتفك، اطلب من المدير إعادة إصدار رمز الدخول.",
            423,
        )

    # A helper must always have a TOTP secret; a row with neither a password
    # nor a secret is an invalid account, never an unauthenticated way in.
    if account.password_hash is None and account.totp_secret is None:
        return LoginOutcome(
            None,
            "invalid_credentials",
            "اسم الحساب أو رمز التحقق غير صحيح.",
            401,
        )

    # The owner is the only account with a password; a helper never sees a
    # password prompt and this branch is unreachable for them.
    password_ok = True
    if account.password_hash is not None:
        password_ok = verify_password(account, password)

    code_ok = True
    if account.totp_secret is not None:
        code_ok = _verify_totp(account, code)

    if not password_ok or not code_ok:
        _register_failure(account, moment)
        return LoginOutcome(
            None,
            "invalid_credentials",
            "اسم الحساب أو رمز التحقق غير صحيح.",
            401,
        )

    account.failed_attempts = 0
    account.locked_until = None
    account.last_login_at = moment
    return LoginOutcome(account)


def issue_session(account: StaffAccount, settings: Settings) -> str:
    serializer = URLSafeTimedSerializer(
        settings.secret_key.get_secret_value(), salt=SESSION_SALT
    )
    return serializer.dumps(
        {
            "account_id": account.id,
            "account_name": account.account_name,
            "can_manage_users": bool(account.can_manage_users),
        }
    )


def read_session(
    token: str | None, settings: Settings
) -> dict[str, Any] | None:
    if not token:
        return None
    serializer = URLSafeTimedSerializer(
        settings.secret_key.get_secret_value(), salt=SESSION_SALT
    )
    try:
        payload = serializer.loads(token, max_age=settings.session_max_age_seconds)
    except (SignatureExpired, BadSignature):
        return None
    if not isinstance(payload, dict) or "account_id" not in payload:
        return None
    return payload


def set_session_cookie(response: Response, account: StaffAccount, settings: Settings) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=issue_session(account, settings),
        max_age=settings.session_max_age_seconds,
        httponly=True,
        secure=True,
        samesite="strict",
        path="/",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        httponly=True,
        secure=True,
        samesite="strict",
    )
