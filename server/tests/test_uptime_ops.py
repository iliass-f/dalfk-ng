"""Story 4.4 — the two-plane uptime watch and the standing production cadences.

Like the Story-4.3 deploy contract, these are text-level assertions against the
checked-in ops source: the external prober's write-only ntfy topic, the host
cron that runs beside the backup scripts, the external TLS-grade scan tied to
Caddy's renewal event, the weekly production Lighthouse capture, the pdf.js
pin-review tickler, and the runbook that records the two planes and NFR-6's
monthly ≥ 99.5% evidence.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEPLOY = REPO_ROOT / "deploy"
SCRIPTS = DEPLOY / "scripts"
ANSIBLE_SITE = (DEPLOY / "ansible" / "site.yml").read_text(encoding="utf-8")
ENV_EXAMPLE = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
PROVISION_EXAMPLE = (DEPLOY / "provision.env.example").read_text(encoding="utf-8")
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


def test_checks_script_runs_the_three_standing_cadences() -> None:
    script = _script("checks.sh")

    assert os.access(SCRIPTS / "checks.sh", os.X_OK)
    for command in ("lighthouse)", "tls)", "pin-review)"):
        assert command in script
    assert "python -m app.production_checks" in script
    # The checks run beside the database they report on, through Compose.
    assert "docker compose" in script
    assert "exec -T app" in script
    assert "/var/lib/dalfk/reports" in script


def test_tls_scan_fires_on_the_caddy_renewal_event() -> None:
    script = _script("checks.sh")

    # The daily cron is a renewal watcher, not a blind weekly scan.
    assert "certificate obtained" in script
    assert "certificate renewed" in script
    assert "DALFK_TLS_FORCE" in script
    assert "tls-last-scan" in script or "last-scan" in script


def test_pdfjs_pin_review_carries_the_device_floor() -> None:
    script = _script("checks.sh")
    cli = (REPO_ROOT / "server" / "app" / "production_checks.py").read_text(
        encoding="utf-8"
    )

    assert "pin-review" in script
    assert "DALFK_PDFJS_PIN" in script
    assert "NFR-15" in cli or "device floor" in cli.lower()


def test_ansible_installs_the_cadence_beside_the_backup_role() -> None:
    role = _role("checks")

    assert "checks.sh" in role
    assert "cron" in role
    assert "lighthouse" in role
    assert "tls" in role
    assert "pin-review" in role
    assert "/var/lib/dalfk/reports" in role
    assert re.search(r"weekday:\s*[\"']?1", role)
    assert "day:" in role and "hour:" in role and "minute:" in role

    assert "role: checks" in ANSIBLE_SITE
    # Installed after the stack and its backup sibling, before the first seed.
    assert ANSIBLE_SITE.index("role: stack") < ANSIBLE_SITE.index("role: checks")
    assert ANSIBLE_SITE.index("role: backup") < ANSIBLE_SITE.index("role: checks")
    assert ANSIBLE_SITE.index("role: checks") < ANSIBLE_SITE.index("role: restore")


def test_ntfy_opens_a_write_only_uptime_topic_for_the_external_prober() -> None:
    script = _script("ntfy-provision.sh")

    assert "uptime" in script
    # A free prober posts with a plain URL (no custom headers): anonymous
    # publish to this one topic, while reads stay denied and orders stays
    # read-write only for the device user.
    assert "everyone" in script
    assert "write-only" in script
    assert "read-write" in script


def test_runbook_documents_the_external_and_on_box_planes() -> None:
    text = (REPO_ROOT / "docs" / "runbooks" / "uptime-monitoring.md").read_text(
        encoding="utf-8"
    )

    for token in (
        "UptimeRobot",
        "5-minute",
        "/api/health",
        "email",
        "ntfy",
        "99.5",
        "status page",
        "monthly",
    ):
        assert token in text, f"runbook is missing {token!r}"
    assert "external" in text.lower()
    assert "on-box" in text.lower() or "on the box" in text.lower()


def test_monthly_evidence_and_launch_checklist_are_ready() -> None:
    runbook = (
        REPO_ROOT / "docs" / "runbooks" / "uptime-monitoring.md"
    ).read_text(encoding="utf-8")
    assert "monthly report" in runbook.lower()
    assert "NFR-6" in runbook

    checklist = (SCRIPTS / "cutover-checklist.md").read_text(encoding="utf-8")
    for token in ("Lighthouse", "TLS", "pdf.js", "Uptime", "monthly"):
        assert token in checklist, f"launch checklist is missing {token!r}"


def test_production_variables_document_the_checks() -> None:
    assert "DALFK_PSI_API_KEY=" in ENV_EXAMPLE
    assert "DALFK_UPTIME_STATUS_URL=" in ENV_EXAMPLE
    assert "DALFK_UPTIME_STATUS_URL=" in PROVISION_EXAMPLE


def test_grafana_app_faults_still_alert_through_ntfy() -> None:
    for uid in ("dalfk-error-rate", "dalfk-latency-p95", "dalfk-backup-stale"):
        assert uid in ALERT_RULES
    assert "receiver: dalfk-alerts" in ALERT_RULES
    contact = (
        DEPLOY
        / "ansible"
        / "roles"
        / "stack"
        / "templates"
        / "grafana"
        / "contact-points.yaml.j2"
    ).read_text(encoding="utf-8")
    assert "http://ntfy:80/orders" in contact
