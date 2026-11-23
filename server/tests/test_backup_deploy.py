"""Story 4.3 — the backup/restore operational contract.

Like Story 4.1, the production backup path is checked-in ops source: a host
cron wrapper, a one-command restore, the Ansible role that installs both, the
compose bind that makes the archive visible to rclone and the app, and the
Grafana metric the Story-4.2 alert already watches. These text-level
assertions keep the owner's disaster-recovery path from drifting away from the
code it protects.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from app.config import get_settings
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader

REPO_ROOT = Path(__file__).resolve().parents[2]
DEPLOY = REPO_ROOT / "deploy"
SCRIPTS = DEPLOY / "scripts"
COMPOSE = (DEPLOY / "compose.yaml").read_text(encoding="utf-8")
ANSIBLE_SITE = (DEPLOY / "ansible" / "site.yml").read_text(encoding="utf-8")
ENV_EXAMPLE = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
ALERT_RULES = (
    DEPLOY / "grafana" / "provisioning" / "alerting" / "alert-rules.yaml"
).read_text(encoding="utf-8")


def _script(name: str) -> str:
    path = SCRIPTS / name
    assert path.exists(), f"{name} must live in deploy/scripts"
    return path.read_text(encoding="utf-8")


def _role(name: str) -> str:
    root = DEPLOY / "ansible" / "roles" / name
    assert root.is_dir(), f"role {name} missing"
    return "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(root.rglob("*"))
        if path.is_file()
    )


def test_daily_backup_uses_the_online_api_through_the_app_container() -> None:
    script = _script("backup.sh")

    # One entry point for cron: daily, weekly verification, status.
    assert "daily)" in script
    assert "verify)" in script
    assert "python -m app.backup run" in script
    assert "python -m app.backup verify" in script
    # The backup runs beside the DB it protects, never as a raw file copy.
    assert "docker compose" in script
    assert "exec -T app" in script
    assert "raw copy" in script.lower() or "online" in script.lower()


def test_rclone_copies_off_site_and_ages_out_copies_for_dr3() -> None:
    script = _script("backup.sh")

    assert "rclone" in script
    assert "DALFK_RCLONE_REMOTE" in script
    # `copy` + an age-based delete keeps a longer off-site window than the
    # local rotation; `sync` alone would delete old copies immediately.
    assert "rclone copy" in script
    assert "rclone delete" in script
    assert "--min-age" in script
    assert "DALFK_BACKUP_OFFSITE_RETENTION_DAYS" in script
    # The off-site result lands on the owner's screen.
    assert "mark-offsite" in script


def test_restore_is_one_owner_runnable_command() -> None:
    script = _script("restore.sh")

    assert os.access(SCRIPTS / "restore.sh", os.X_OK)
    assert "python -m app.backup restore" in script
    assert "--yes" in script
    # Serving must stop before the database volume is replaced.
    assert "stop app" in script or "stop builder" in script
    assert "up -d" in script
    # A health check close the loop instead of leaving the owner guessing.
    assert "/api/health" in script


def test_ansible_installs_the_daily_and_weekly_cadence() -> None:
    role = _role("backup")

    assert "rclone" in role
    assert "cron" in role
    assert "backup.sh" in role
    assert "restore.sh" in role
    assert "daily" in role
    assert "verify" in role
    # Sunday 03:00 verification and a daily 02:30 backup are the documented
    # cadence (Africa/Casablanca on the droplet's clock).
    assert re.search(r"weekday:\s*[\"']?0", role)
    assert "hour:" in role and "minute:" in role
    assert "backups" in role

    assert "role: backup" in ANSIBLE_SITE
    # Backups are armed before seed-restore starts the full stack.
    assert ANSIBLE_SITE.index("role: stack") < ANSIBLE_SITE.index("role: backup")
    assert ANSIBLE_SITE.index("role: backup") < ANSIBLE_SITE.index("role: restore")


def test_compose_exposes_the_backup_directory_and_settings() -> None:
    app_block = re.search(
        r"\n  app:\n(.*?)(?=\n  [a-z][a-z0-9-]*:\n|\nvolumes:|\Z)",
        COMPOSE,
        re.DOTALL,
    )
    assert app_block
    block = app_block.group(0)
    assert "./backups:/backups" in block
    assert "DALFK_BACKUP_ROOT: /backups" in block

    for variable in (
        "DALFK_BACKUP_ROOT",
        "DALFK_BACKUP_LOCAL_RETENTION_DAYS",
        "DALFK_BACKUP_OFFSITE_RETENTION_DAYS",
        "DALFK_BACKUP_SCHEDULE_HOUR",
        "DALFK_BACKUP_SCHEDULE_MINUTE",
        "DALFK_RCLONE_REMOTE",
    ):
        assert f"{variable}=" in ENV_EXAMPLE, f"{variable} is undocumented"


def test_the_story_42_backup_alert_now_has_its_metric() -> None:
    assert "dalfk_backup_last_success_timestamp_seconds" in ALERT_RULES
    # The rule may keep NoData = OK (an empty shop is not an outage), but the
    # "until Story 4.3" note is stale and must not survive the story.
    assert "until Story" not in ALERT_RULES


def test_the_backup_gauge_reads_the_status_file(monkeypatch) -> None:
    import app.observability as observability

    monkeypatch.setattr(
        observability,
        "last_backup_success_timestamp",
        lambda settings: 1_700_000_000.0,
    )
    reader = InMemoryMetricReader()
    provider = MeterProvider(metric_readers=[reader])

    observability.register_backup_gauge(provider, get_settings())

    data = reader.get_metrics_data()
    assert data is not None
    points = [
        point
        for resource in data.resource_metrics
        for scope in resource.scope_metrics
        for metric in scope.metrics
        for point in metric.data.data_points
    ]
    names = [
        metric.name
        for resource in data.resource_metrics
        for scope in resource.scope_metrics
        for metric in scope.metrics
    ]
    assert "dalfk.backup.last_success_timestamp_seconds" in names
    assert points
    assert getattr(points[0], "value", None) == 1_700_000_000.0


def test_the_backup_gauge_emits_nothing_before_the_first_backup(
    monkeypatch,
) -> None:
    import app.observability as observability

    monkeypatch.setattr(
        observability, "last_backup_success_timestamp", lambda settings: None
    )
    reader = InMemoryMetricReader()
    provider = MeterProvider(metric_readers=[reader])

    observability.register_backup_gauge(provider, get_settings())

    data = reader.get_metrics_data()
    points = [
        point
        for resource in (data.resource_metrics if data else [])
        for scope in resource.scope_metrics
        for metric in scope.metrics
        for point in metric.data.data_points
    ]
    assert points == []


def test_the_runbook_is_bilingual_and_names_the_owner_commands() -> None:
    runbook = (REPO_ROOT / "docs" / "runbooks" / "backup-restore.md").read_text(
        encoding="utf-8"
    )

    assert "./restore.sh" in runbook or "deploy/scripts/restore.sh" in runbook
    assert "rclone config" in runbook
    assert "OneDrive" in runbook
    assert "30" in runbook  # the off-site retention window is stated
    assert "7" in runbook  # the local rotation window is stated
    assert "استعادة" in runbook  # Arabic half of the bilingual runbook
    assert "restore test" in runbook.lower()
