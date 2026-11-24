"""The parrot: every new order announces itself three ways (Story 5.3).

Channel one is the sound the shop's tablet makes, channel two the ntfy push
that also survives the tablet being locked, and channel three the email in the
shop's own mailbox. The sound and the push are the same ntfy notification: a
high-priority message carrying only the order id and the plain Arabic
«طلب جديد». Customer details are read from the Ledger, never broadcast (DR-3).

Both legs are durable ``jobs`` rows queued in the transaction that creates the
order, so a crashed or restarted process still announces the order. Delivery is
a server-side worker — independent of any open admin tab.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import json
import logging
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings, secret_value
from app.db import session_scope_for
from app.models.base import utc_now
from app.models.enums import JobStatus, OrderSource
from app.models.jobs import Job
from app.models.order import Order
from app.services import notify

logger = logging.getLogger(__name__)

PUSH_KIND = "push"
ORDERS_TOPIC = "orders"
NEW_ORDER_MESSAGE = "طلب جديد"
# ntfy priority 5 is urgent: the device plays its sound even with the app in
# the background. The tag makes the notification readable at a glance.
PUSH_PRIORITY = 5
PUSH_TAGS = ("rotating_light",)

RETRY_MESSAGE = "تعذّر إرسال التنبيه. ستُعاد المحاولة تلقائيًا."
EXHAUSTED_MESSAGE = "تعذّر إرسال التنبيه بعد استنفاد المحاولات."

SOURCE_LABELS = {
    OrderSource.WEB.value: "ويب",
    OrderSource.WHATSAPP.value: "واتساب",
    OrderSource.PHONE.value: "هاتف",
}


@dataclass(frozen=True)
class PushBatch:
    processed: int
    done: int
    failed: int


class NtfyError(RuntimeError):
    """The push endpoint refused or was unreachable."""


def build_push_payload(order: Order, settings: Settings) -> dict[str, Any]:
    """The minimized wire payload: order id plus a plain Arabic notice.

    No name, phone, city, note, title or total is included. Staff open the
    Ledger (one tap away) for anything more.
    """
    return {
        "topic": settings.ntfy_orders_topic or ORDERS_TOPIC,
        "title": NEW_ORDER_MESSAGE,
        "message": NEW_ORDER_MESSAGE,
        "order_id": order.id,
        "priority": PUSH_PRIORITY,
        "tags": list(PUSH_TAGS),
    }


def _authorization(settings: Settings) -> str:
    """Bearer device token when present, else the service user's basic auth."""
    token = secret_value(settings.ntfy_orders_token)
    if token:
        return f"Bearer {token}"
    user = settings.ntfy_orders_user or ""
    password = secret_value(settings.ntfy_orders_password)
    if user and password:
        pair = base64.b64encode(f"{user}:{password}".encode()).decode("ascii")
        return f"Basic {pair}"
    raise NtfyError("ntfy_credentials_missing")


def send_via_ntfy(payload: dict[str, Any], settings: Settings) -> None:
    """Publish one notification to the ACL-protected topic."""
    if not settings.ntfy_publish_configured:
        raise NtfyError("ntfy_not_configured")

    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(
        f"{settings.ntfy_base_url.rstrip('/')}/",
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Authorization": _authorization(settings),
        },
    )
    try:
        with urlopen(  # noqa: S310 - configured shop endpoint, not user input
            request, timeout=max(1, settings.ntfy_publish_timeout_seconds)
        ) as response:
            if response.status >= 300:
                raise NtfyError(f"ntfy_status_{response.status}")
    except HTTPError as exc:
        raise NtfyError(f"ntfy_status_{exc.code}") from exc
    except URLError as exc:
        raise NtfyError("ntfy_unreachable") from exc
    except TimeoutError as exc:
        raise NtfyError("ntfy_timeout") from exc


def queue_push(
    session: Session,
    order: Order,
    settings: Settings,
    *,
    max_attempts: int = notify.DEFAULT_MAX_ATTEMPTS,
) -> Job:
    """Persist the push job atomically with the order that caused it."""
    job = Job(
        kind=PUSH_KIND,
        payload=build_push_payload(order, settings),
        status=JobStatus.PENDING,
        attempts=0,
        max_attempts=max(1, max_attempts),
    )
    session.add(job)
    session.flush()
    return job


def _email_text(order: Order, settings: Settings) -> str:
    lines = "، ".join(
        f"{item.get('title')} × {item.get('quantity')}"
        for item in (order.line_items or [])
    )
    source = SOURCE_LABELS.get(OrderSource(order.source).value, order.source)
    total = f"{order.total_centimes / 100:.2f} درهم"
    ledger = f"{settings.public_origin.rstrip('/')}/admin/orders"
    return (
        "وصل طلب جديد إلى الدار.\n\n"
        f"رقم الطلب: {order.id}\n"
        f"المصدر: {source}\n"
        f"الكتب: {lines}\n"
        f"المجموع: {total}\n\n"
        f"افتح سجل الطلبات: {ledger}\n"
        "بيانات العميل في السجل، لا في هذه الرسالة."
    )


def queue_order_alert(
    session: Session,
    order: Order,
    settings: Settings,
    *,
    max_attempts: int = notify.DEFAULT_MAX_ATTEMPTS,
) -> list[Job]:
    """Queue every configured leg for a freshly created order.

    Called from ``orders.create_order`` for every source. An unconfigured
    channel (local development, tests) queues nothing rather than a job that
    can never succeed.
    """
    jobs: list[Job] = []
    if settings.ntfy_publish_configured:
        jobs.append(
            queue_push(session, order, settings, max_attempts=max_attempts)
        )

    recipient = settings.order_alert_recipient
    if recipient and settings.smtp_configured:
        jobs.append(
            notify.queue_email(
                session,
                to=recipient,
                subject=f"طلب جديد #{order.id}",
                text=_email_text(order, settings),
                max_attempts=max_attempts,
            )
        )
    return jobs


def process_push_job(
    session: Session,
    job: Job,
    *,
    settings: Settings | None = None,
    sender=send_via_ntfy,
) -> Job:
    """Attempt one push; a failure returns it to the queue until exhausted."""
    config = settings or get_settings()
    if not notify.claim_job(session, job):
        return job

    try:
        sender(dict(job.payload or {}), config)
    except Exception:  # noqa: BLE001 - a dead channel is data, not a crash
        logger.exception("push job %s failed", job.id)
        if job.attempts >= job.max_attempts:
            job.status = JobStatus.FAILED
            job.error_code = "ntfy_send_failed"
            job.error_message = EXHAUSTED_MESSAGE
            job.finished_at = utc_now()
        else:
            job.status = JobStatus.PENDING
            job.error_code = "ntfy_retry"
            job.error_message = RETRY_MESSAGE
        session.commit()
        return job

    job.status = JobStatus.DONE
    job.error_code = None
    job.error_message = None
    job.finished_at = utc_now()
    session.commit()
    return job


def run_pending_pushes(
    session: Session,
    *,
    settings: Settings | None = None,
    sender=send_via_ntfy,
    limit: int = 25,
) -> PushBatch:
    config = settings or get_settings()
    pending = session.scalars(
        select(Job)
        .where(Job.kind == PUSH_KIND, Job.status == JobStatus.PENDING)
        .order_by(Job.id.asc())
        .limit(max(1, limit))
    ).all()

    done = failed = 0
    for job in pending:
        process_push_job(session, job, settings=config, sender=sender)
        if job.status is JobStatus.DONE:
            done += 1
        elif job.status is JobStatus.FAILED:
            failed += 1
    return PushBatch(processed=len(pending), done=done, failed=failed)


def run_push_batch(settings: Settings | None = None) -> PushBatch:
    """Open a session, deliver a small batch, close. Used by the poller."""
    config = settings or get_settings()
    with session_scope_for(config) as session:
        return run_pending_pushes(session, settings=config)


async def push_worker_loop(settings: Settings | None = None) -> None:
    """Background poller: the announcement never waits for a request."""
    config = settings or get_settings()
    while True:
        try:
            await asyncio.to_thread(run_push_batch, config)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - the poller survives one bad batch
            logger.exception("push worker batch failed")
        await asyncio.sleep(max(1, config.push_poll_seconds))


async def stop_worker_loop(task: asyncio.Task[None] | None) -> None:
    if task is None:
        return
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
