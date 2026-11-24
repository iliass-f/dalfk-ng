"""Story 5.3 — the parrot's operational contract.

Text-level assertions against the checked-in ops source: the ACL-protected
ntfy ``orders`` topic (deny-all default, per-device tokens issued at
enrollment, unauthenticated access refused), the one notification subsystem
Grafana and the uptime prober also ride, the app's in-network publish
credentials, and the bilingual runbook that carries NFR-11's 60-second
measurement protocol.
"""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEPLOY = REPO_ROOT / "deploy"
SCRIPTS = DEPLOY / "scripts"
COMPOSE = (DEPLOY / "compose.yaml").read_text(encoding="utf-8")
ENV_TEMPLATE = (
    DEPLOY / "ansible" / "roles" / "stack" / "templates" / "env.j2"
).read_text(encoding="utf-8")
ENV_EXAMPLE = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
STACK_TASKS = (
    DEPLOY / "ansible" / "roles" / "stack" / "tasks" / "main.yml"
).read_text(encoding="utf-8")


def _script(name: str) -> str:
    path = SCRIPTS / name
    assert path.exists(), f"{name} must live in deploy/scripts"
    return path.read_text(encoding="utf-8")


def test_ntfy_is_deny_all_so_anonymous_publish_and_subscribe_are_refused() -> None:
    assert "NTFY_AUTH_FILE: /var/lib/ntfy/user.db" in COMPOSE
    assert "NTFY_AUTH_DEFAULT_ACCESS: deny-all" in COMPOSE
    assert 'NTFY_ENABLE_SIGNUP: "false"' in COMPOSE
    # ntfy is never published directly: only Caddy's /ntfy/* surface exists.
    assert "ports:" not in COMPOSE.split("ntfy:", 1)[1].split("volumes:", 1)[0]


def test_the_orders_topic_is_read_write_only_for_the_device_user() -> None:
    provision = _script("ntfy-provision.sh")

    assert 'NTFY_TOPIC="${NTFY_ORDERS_TOPIC:-orders}"' in provision
    assert 'access "$NTFY_USER" "$NTFY_TOPIC" read-write' in provision
    # The external prober's topic is write-only; orders stays closed to
    # everyone else — the script never opens orders to `everyone`.
    assert 'access everyone "$NTFY_TOPIC"' not in provision


def test_per_device_tokens_are_issued_at_enrollment() -> None:
    enroll = _script("ntfy-enroll-device.sh")

    assert os.access(SCRIPTS / "ntfy-enroll-device.sh", os.X_OK)
    assert "ntfy token add" in enroll
    assert "--label" in enroll
    assert "0600" in enroll or "chmod 600" in enroll
    assert "/etc/dalfk/ntfy-tokens" in enroll
    # A device label can never escape the token directory.
    assert "[A-Za-z0-9_-]" in enroll or "a-zA-Z0-9" in enroll
    assert "rotate" in enroll.lower()

    provision = _script("ntfy-provision.sh")
    assert "ntfy token add" in provision
    assert "ntfy-orders-token" in provision


def test_the_app_publishes_inside_the_compose_network_with_credentials() -> None:
    for variable in (
        "DALFK_NTFY_BASE_URL=http://ntfy:80",
        "DALFK_NTFY_ORDERS_USER=orders",
        "DALFK_NTFY_ORDERS_PASSWORD={{ dalfk_ntfy_orders_password }}",
        "DALFK_ORDER_ALERT_EMAIL=",
    ):
        assert variable in ENV_TEMPLATE, variable

    # The same subsystem carries Grafana's app-fault alerts.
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

    # The enrollment helper ships beside the provisioner.
    assert "ntfy-enroll-device.sh" in STACK_TASKS


def test_local_environment_documents_the_parrot_channels() -> None:
    for variable in (
        "DALFK_NTFY_BASE_URL=",
        "DALFK_NTFY_ORDERS_TOPIC=orders",
        "DALFK_NTFY_ORDERS_USER=",
        "DALFK_NTFY_ORDERS_PASSWORD=",
        "DALFK_NTFY_ORDERS_TOKEN=",
        "DALFK_ORDER_ALERT_EMAIL=",
    ):
        assert variable in ENV_EXAMPLE, variable


def test_the_runbook_carries_the_acl_and_the_sixty_second_measurement() -> None:
    runbook = (
        REPO_ROOT / "docs" / "runbooks" / "order-notifications.md"
    ).read_text(encoding="utf-8")

    for token in (
        "60",
        "طلب جديد",
        "ntfy",
        "email",
        "sound",
        "403",
        "per-device",
        "enroll",
        "Grafana",
        "uptime",
        "NFR-11",
        "DR-3",
    ):
        assert token in runbook, f"runbook is missing {token!r}"
    assert "ten" in runbook.lower() or "10" in runbook
