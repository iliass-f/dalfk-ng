"""Application configuration.

Settings are loaded from the process environment (and an optional `.env`
file). `database_url` and `secret_key` have no defaults: a deployment missing
them fails at startup with a validation error instead of serving with a
half-configured security model.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def secret_value(value: SecretStr | str | None) -> str:
    """Read a secret that may be a ``SecretStr`` or a test-supplied string.

    ``Settings.model_copy(update=…)`` skips validation, so unit tests can hand
    back a plain string. Production always receives a ``SecretStr``.
    """
    if value is None:
        return ""
    if isinstance(value, SecretStr):
        return value.get_secret_value()
    return str(value)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DALFK_",
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"

    # Required: no accidental production fallbacks.
    database_url: str
    secret_key: SecretStr

    media_root: Path = Path("media")
    # Uploads wait here while queued. Deliberately outside ``media_root``: an
    # unwatermarked source must never sit inside the publicly served volume
    # (DR-1). Production maps it to its own volume (see compose files).
    ingest_staging_root: Path = Path("ingest-staging")
    web_static_root: Path = Path("../data/web-static")
    admin_root: Path = Path("../data/admin")
    # Cutover freeze (Story 3.4): the file is created by the runbook inside the
    # shared data volume; mutating admin routes answer 423 while it exists.
    admin_freeze_file: Path = Path("../data/admin-frozen")

    # Story 1.3 pipeline: the in-process runner polls the jobs table and the
    # monthly 5% audit fires through APScheduler. Both stay off in tests.
    media_worker_enabled: bool = True
    media_jobs_poll_seconds: int = 5
    media_process_pool: bool = True
    media_audit_enabled: bool = True
    ghostscript_binary: str = "gs"

    # Shared secret for the compose-network builder's read-only /api/internal
    # calls. Caddy already answers 404 for the prefix; the token is the second
    # fence (defense in depth). Unset in local API-only development; required
    # in production, where the internal API refuses to serve without it.
    internal_api_token: SecretStr | None = None

    # Story 2.1 auth. The cookie is signed by `secret_key` (itsdangerous), not
    # a JWT; 12h sliding expiry. The login limiter is separate from the
    # per-account lockout (10 failures / 5 minutes).
    session_cookie_name: str = "dalfk_staff_session"
    session_max_age_seconds: int = 12 * 60 * 60
    login_rate_limit_enabled: bool = True
    login_rate_limit: str = "5/minute"

    # Story 2.7 owner recovery. The magic link points at the admin SPA; the
    # address is the account's own mailbox (set at bootstrap), not a global.
    public_origin: str = "http://localhost:8443"
    recovery_link_ttl_seconds: int = 15 * 60
    # Story 1.9's anti-abuse window. Story 4.5 turns it off only on the
    # rehearsal stack to measure NFR-5's raw search p95 at 100 concurrent users;
    # production always keeps it on (a 429 in a load report is a gate failure).
    search_rate_limit_enabled: bool = True
    # Story 5.1's ledger day boundary and duplicate prompt window. The shop's
    # timezone is configuration, never hardcoded in the admin UI (Story 5.2's
    # working-hours stale flag reads the same setting).
    shop_timezone: str = "Africa/Casablanca"
    order_duplicate_window_minutes: int = 10
    # Story 5.2's stale flag: an uncontacted order older than four *working*
    # hours in these hours/days flags itself. Monday = 0, Sunday = 6.
    shop_open_hour: int = 9
    shop_close_hour: int = 18
    shop_workdays: str = "0,1,2,3,4,5"
    # Story 5.9 — the customer-data lifecycle. Completed orders older than a
    # calendar 24 months are reduced to anonymous sales statistics by a daily
    # job; on-request deletions propagate to backups through rotation.
    order_anonymization_enabled: bool = True
    order_anonymization_after_months: int = 24
    order_anonymization_hour: int = 3
    order_anonymization_minute: int = 15

    # Story 4.4 — the weekly production Lighthouse capture calls PageSpeed
    # Insights (Google's hosted Lighthouse, mobile strategy). No key is
    # required for the anonymous quota; setting one avoids shared throttling.
    psi_api_key: SecretStr | None = None

    # Outbound email through the shop's existing mailbox, via the jobs table
    # (Story 2.7; Epic 5's parrot reuses this service). Empty host disables
    # real delivery in local development and tests.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_from: str = ""
    smtp_security: Literal["starttls", "ssl", "none"] = "starttls"
    email_worker_enabled: bool = True
    email_poll_seconds: int = 15

    # Story 5.3 — the parrot. Every order queues a minimized push to the
    # ACL-protected ntfy `orders` topic and an email through the SMTP queue
    # above. Empty base URL disables the push leg (local development and
    # tests); production publishes inside the compose network with the same
    # credentials Ansible already provisions.
    ntfy_base_url: str = ""
    ntfy_orders_topic: str = "orders"
    ntfy_orders_token: SecretStr | None = None
    ntfy_orders_user: str | None = None
    ntfy_orders_password: SecretStr | None = None
    ntfy_publish_timeout_seconds: int = 10
    push_worker_enabled: bool = True
    push_poll_seconds: int = 10
    # Where the order email goes. Defaults to the shop's own From mailbox.
    order_alert_email: str = ""

    # Story 4.3 — backups. The host cron runs `python -m app.backup` inside the
    # app container against the mounted backup directory; the status file there
    # feeds both the owner's admin screen and the Grafana stale-backup alert.
    # Local rotation keeps one week; rclone ages OneDrive copies out at 30 days
    # (DR-3's deletion-propagation window).
    backup_root: Path = Path("../data/backups")
    backup_local_retention_days: int = 7
    backup_offsite_retention_days: int = 30
    backup_schedule_hour: int = 2
    backup_schedule_minute: int = 30
    backup_timezone: str = "Africa/Casablanca"
    backup_restore_sample_size: int = 5

    otel_enabled: bool = True
    # Story 4.2 — export OTLP to the self-hosted Victoria plane. These are
    # full signal URLs (…/opentelemetry/v1/metrics, …/v1/logs). Empty means
    # "instrument locally but export nowhere" (local dev, tests).
    otel_service_name: str = "dalfk-ng-api"
    otel_metrics_endpoint: str = ""
    otel_logs_endpoint: str = ""
    otel_export_interval_seconds: int = 10
    request_log_enabled: bool = True
    sql_echo: bool = False

    @property
    def is_production(self) -> bool:
        return self.environment == "production"
    @property
    def smtp_configured(self) -> bool:
        return bool(self.smtp_host and self.smtp_from)

    @property
    def ntfy_publish_configured(self) -> bool:
        """A push is possible only with a base URL and a publish credential."""
        if not self.ntfy_base_url:
            return False
        token = secret_value(self.ntfy_orders_token)
        password = secret_value(self.ntfy_orders_password)
        return bool(token or (self.ntfy_orders_user and password))

    @property
    def order_alert_recipient(self) -> str:
        """The mailbox the parrot emails; falls back to the shop's From."""
        return (self.order_alert_email or self.smtp_from).strip()


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance (fails fast when invalid)."""
    # pydantic-settings populates required fields from the environment; pyright
    # cannot see that source of truth, so the call-arg report is suppressed.
    return Settings()  # pyright: ignore[reportCallIssue]
