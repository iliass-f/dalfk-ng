"""Outbound email through the ``jobs`` table (Story 2.7).

The owner's magic link is the first user; Epic 5's parrot email leg reuses this
service unchanged. A queued email is a durable row, so a crashed or restarted
process simply retries pending work — the same restart-safe posture as the
media queue, without coupling the two.

Delivery is deliberately concrete: the shop's own SMTP mailbox, no vendor. The
``sender`` parameter lets tests (and staging) capture a message without a live
server; production passes the default SMTP sender.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import smtplib
from collections.abc import Callable
from dataclasses import dataclass
from email.message import EmailMessage

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import session_scope_for
from app.models.base import utc_now
from app.models.enums import JobStatus
from app.models.jobs import Job

logger = logging.getLogger(__name__)

DEFAULT_MAX_ATTEMPTS = 3
EMAIL_KIND = "email"

Sender = Callable[[EmailMessage, Settings], None]

RETRY_MESSAGE = "تعذّر إرسال البريد. ستُعاد المحاولة تلقائيًا."
EXHAUSTED_MESSAGE = "تعذّر إرسال البريد بعد استنفاد المحاولات."


@dataclass(frozen=True)
class EmailBatch:
    processed: int
    done: int
    failed: int


def queue_email(
    session: Session,
    *,
    to: str,
    subject: str,
    text: str,
    max_attempts: int = DEFAULT_MAX_ATTEMPTS,
) -> Job:
    """Persist one email job atomically with the action that caused it."""
    job = Job(
        kind=EMAIL_KIND,
        payload={"to": to, "subject": subject, "text": text},
        status=JobStatus.PENDING,
        attempts=0,
        max_attempts=max(1, max_attempts),
    )
    session.add(job)
    session.flush()
    return job


def send_via_smtp(message: EmailMessage, settings: Settings) -> None:
    """Send through the shop's mailbox (STARTTLS by default)."""
    if not settings.smtp_configured:
        raise RuntimeError("smtp_not_configured")

    if settings.smtp_security == "ssl":
        client: smtplib.SMTP = smtplib.SMTP_SSL(
            settings.smtp_host, settings.smtp_port, timeout=20
        )
    else:
        client = smtplib.SMTP(
            settings.smtp_host, settings.smtp_port, timeout=20
        )

    with client:
        client.ehlo()
        if settings.smtp_security == "starttls":
            client.starttls()
            client.ehlo()
        if settings.smtp_username:
            password = (
                settings.smtp_password.get_secret_value()
                if settings.smtp_password is not None
                else ""
            )
            client.login(settings.smtp_username, password)
        client.send_message(message)


def _message(job: Job, settings: Settings) -> EmailMessage:
    payload = job.payload or {}
    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = str(payload.get("to", ""))
    message["Subject"] = str(payload.get("subject", ""))
    message.set_content(str(payload.get("text", "")), subtype="plain", charset="utf-8")
    return message


def claim_job(session: Session, job: Job) -> bool:
    """Atomically take a pending job; two pollers can never process one row."""
    if job.id is None:
        return False
    result = session.execute(
        update(Job)
        .where(Job.id == job.id, Job.status == JobStatus.PENDING)
        .values(
            status=JobStatus.PROCESSING,
            attempts=Job.attempts + 1,
            started_at=utc_now(),
            finished_at=None,
            error_code=None,
            error_message=None,
        )
        .execution_options(synchronize_session="fetch")
    )
    session.commit()
    session.refresh(job)
    return getattr(result, "rowcount", 0) == 1


def process_job(
    session: Session,
    job: Job,
    *,
    settings: Settings | None = None,
    sender: Sender = send_via_smtp,
) -> Job:
    """Attempt one email; a failure returns it to the queue until exhausted."""
    config = settings or get_settings()
    if not claim_job(session, job):
        return job

    try:
        sender(_message(job, config), config)
    except Exception:  # noqa: BLE001 - a mailbox failure is data, not a crash
        logger.exception("email job %s failed", job.id)
        if job.attempts >= job.max_attempts:
            job.status = JobStatus.FAILED
            job.error_code = "smtp_send_failed"
            job.error_message = EXHAUSTED_MESSAGE
            job.finished_at = utc_now()
        else:
            job.status = JobStatus.PENDING
            job.error_code = "smtp_retry"
            job.error_message = RETRY_MESSAGE
        session.commit()
        return job

    job.status = JobStatus.DONE
    job.error_code = None
    job.error_message = None
    job.finished_at = utc_now()
    # The body can carry a single-use recovery token; drop it once delivered.
    payload = dict(job.payload or {})
    payload.pop("text", None)
    job.payload = payload
    session.commit()
    return job


def run_pending_emails(
    session: Session,
    *,
    settings: Settings | None = None,
    sender: Sender = send_via_smtp,
    limit: int = 10,
) -> EmailBatch:
    config = settings or get_settings()
    pending = session.scalars(
        select(Job)
        .where(Job.kind == EMAIL_KIND, Job.status == JobStatus.PENDING)
        .order_by(Job.id.asc())
        .limit(max(1, limit))
    ).all()

    done = failed = 0
    for job in pending:
        process_job(session, job, settings=config, sender=sender)
        if job.status is JobStatus.DONE:
            done += 1
        elif job.status is JobStatus.FAILED:
            failed += 1
    return EmailBatch(processed=len(pending), done=done, failed=failed)


def run_email_batch(settings: Settings | None = None) -> EmailBatch:
    """Open a session, deliver a small batch, close. Used by the poller."""
    config = settings or get_settings()
    with session_scope_for(config) as session:
        return run_pending_emails(session, settings=config)


async def email_worker_loop(settings: Settings | None = None) -> None:
    """Background poller: email never blocks a login request."""
    config = settings or get_settings()
    while True:
        try:
            await asyncio.to_thread(run_email_batch, config)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - the poller survives one bad batch
            logger.exception("email worker batch failed")
        await asyncio.sleep(max(1, config.email_poll_seconds))


async def stop_worker_loop(task: asyncio.Task[None] | None) -> None:
    if task is None:
        return
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
