"""APScheduler wiring for the monthly media audit (Story 1.3, NFR-8).

The scheduler is a single in-process instance started in the FastAPI lifespan;
the shop runs one app process, so there is no distributed-lock ceremony. The
trigger is monthly at 03:30 Africa/Casablanca — the shop's quiet hour, after the
backup window.
"""

from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.config import Settings, get_settings
from app.services import customer_data
from app.services.media import audit

logger = logging.getLogger(__name__)

AUDIT_JOB_ID = "media_monthly_audit"
SHOP_TIMEZONE = "Africa/Casablanca"


def create_scheduler(settings: Settings | None = None) -> BackgroundScheduler:
    config = settings or get_settings()
    scheduler = BackgroundScheduler(timezone=SHOP_TIMEZONE)
    if config.media_audit_enabled:
        scheduler.add_job(
            audit.run_monthly_audit_job,
            trigger=CronTrigger(day=1, hour=3, minute=30, timezone=SHOP_TIMEZONE),
            id=AUDIT_JOB_ID,
            replace_existing=True,
            coalesce=True,
            misfire_grace_time=6 * 60 * 60,
            kwargs={"settings": config},
        )
        logger.info("monthly media audit scheduled for day 1 at 03:30 (%s)", SHOP_TIMEZONE)
    if config.order_anonymization_enabled:
        # Story 5.9 — the daily retention pass. Quiet hour, after the 02:30
        # backup, so the day's archive still reflects the previous schedule.
        scheduler.add_job(
            customer_data.run_anonymization_job,
            trigger=CronTrigger(
                hour=max(0, min(23, config.order_anonymization_hour)),
                minute=max(0, min(59, config.order_anonymization_minute)),
                timezone=SHOP_TIMEZONE,
            ),
            id=customer_data.ANONYMIZATION_JOB_ID,
            replace_existing=True,
            coalesce=True,
            misfire_grace_time=6 * 60 * 60,
            kwargs={"settings": config},
        )
        logger.info(
            "order anonymization scheduled daily at %02d:%02d (%s)",
            config.order_anonymization_hour,
            config.order_anonymization_minute,
            SHOP_TIMEZONE,
        )
    return scheduler
