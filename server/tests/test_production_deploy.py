"""Story 4.1 — the production deployment platform contract.

The production platform is an ops artifact, not request-time code: the tests
are deliberately text-level assertions against the checked-in source of truth
(compose.yaml, the production Caddyfile, the Ansible roles, the CI workflow).
They pin the decisions that must never silently drift: the seven-service stack,
per-service memory caps on the 1 GB box, automatic TLS, the unchanged CSP,
create-only droplet automation, hardened SSH/firewall, the load-bearing swap,
and the single owner command.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEPLOY = REPO_ROOT / "deploy"
CI = (REPO_ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
DEPLOY_WORKFLOW = (
    REPO_ROOT / ".github" / "workflows" / "deploy.yml"
).read_text(encoding="utf-8")
COMPOSE = (DEPLOY / "compose.yaml").read_text(encoding="utf-8")
PROD_CADDY = (DEPLOY / "caddy" / "prod.caddy").read_text(encoding="utf-8")
SITE_CADDY = (DEPLOY / "caddy" / "site.caddy").read_text(encoding="utf-8")
ANSIBLE_SITE = (DEPLOY / "ansible" / "site.yml").read_text(encoding="utf-8")
ENV_EXAMPLE = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
PROVISION_EXAMPLE = (DEPLOY / "provision.env.example").read_text(encoding="utf-8")

SERVICES = (
    "app",
    "builder",
    "caddy",
    "victoriametrics",
    "victorialogs",
    "grafana",
    "ntfy",
)


def _role(*parts: str) -> str:
    root = DEPLOY / "ansible" / "roles"
    for part in parts:
        root = root / part
    if root.is_file():
        return root.read_text(encoding="utf-8")
    return "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(root.rglob("*"))
        if path.is_file()
    )


def _service_block(name: str) -> str:
    match = re.search(
        rf"\n  {re.escape(name)}:\n(.*?)(?=\n  [a-z][a-z0-9-]*:\n|\nvolumes:|\Z)",
        COMPOSE,
        re.DOTALL,
    )
    assert match, f"compose.yaml must define the {name} service"
    return match.group(0)


def test_production_stack_runs_all_seven_services() -> None:
    for service in SERVICES:
        assert f"\n  {service}:" in COMPOSE, f"missing {service} in compose.yaml"


def test_every_service_is_bounded_and_restarts() -> None:
    """The 1 GB envelope is real: no unbounded service may exist."""
    for service in SERVICES:
        block = _service_block(service)
        assert "mem_limit:" in block, f"{service} needs a mem_limit"
        assert "restart: unless-stopped" in block


def test_app_and_builder_are_deployed_from_ghcr_images() -> None:
    app = _service_block("app")
    builder = _service_block("builder")
    assert "image: ${DALFK_IMAGE:-ghcr.io/" in app
    assert "image: ${DALFK_BUILDER_IMAGE:-ghcr.io/" in builder
    # No build context in production: CI builds and pushes, the droplet pulls.
    assert "build:" not in app
    assert "build:" not in builder


def test_builder_heap_is_tightened_for_the_1gb_box() -> None:
    assert "--max-old-space-size=256" in _service_block("builder")
    # The builder already defers while ingest is active; the memory controls
    # compose with that behaviour rather than replacing it.
    builder_mjs = (DEPLOY / "builder" / "builder.mjs").read_text(encoding="utf-8")
    assert "ingestActive" in builder_mjs
    assert "ingestDeferMs" in builder_mjs


def test_persistent_volumes_cover_data_media_and_telemetry() -> None:
    for volume in (
        "data:",
        "media:",
        "ingest-staging:",
        "web-static:",
        "victoria-metrics-data:",
        "victoria-logs-data:",
        "grafana-data:",
        "ntfy-data:",
    ):
        assert f"\n  {volume}" in COMPOSE.split("\nvolumes:", 1)[1]


def test_production_caddy_uses_automatic_tls_and_the_shared_policy() -> None:
    # Production never serves Caddy's local CA.
    assert "tls internal" not in PROD_CADDY
    assert "{$SITE_ADDRESS}" in PROD_CADDY
    assert "import /etc/caddy/site.caddy" in PROD_CADDY

    # The one security-header declaration is shared with dev, so the amended
    # CSP cannot drift between environments.
    assert "Content-Security-Policy" in SITE_CADDY
    assert "script-src 'self' 'unsafe-inline'" in SITE_CADDY
    assert "file_server" in SITE_CADDY
    assert "root * /srv/web-static" in SITE_CADDY
    assert "root * /media" in SITE_CADDY
    assert "reverse_proxy app:8000" in SITE_CADDY


def test_ntfy_and_grafana_are_exposed_only_through_named_routes() -> None:
    ntfy_block = re.search(r"handle_path /ntfy/\*.*?\n\t\}", PROD_CADDY, re.DOTALL)
    grafana_block = re.search(r"handle /grafana/\*.*?\n\t\}", PROD_CADDY, re.DOTALL)

    assert ntfy_block, "production Caddy must route /ntfy/*"
    assert "reverse_proxy ntfy:80" in ntfy_block.group(0)
    assert 'X-Robots-Tag "noindex"' in ntfy_block.group(0)
    # The device surface is public; account administration is not.
    assert "/v1/users" in ntfy_block.group(0)
    assert "respond @ntfy_admin" in ntfy_block.group(0)

    assert grafana_block, "production Caddy must route /grafana/*"
    assert "reverse_proxy grafana:3000" in grafana_block.group(0)
    assert 'X-Robots-Tag "noindex"' in grafana_block.group(0)


def test_ansible_runs_the_five_ordered_roles() -> None:
    order = ["droplet", "hardening", "docker", "stack", "restore"]
    positions = [ANSIBLE_SITE.index(f"role: {name}") for name in order]
    assert positions == sorted(positions)

    for name in order:
        assert (DEPLOY / "ansible" / "roles" / name).is_dir(), f"role {name} missing"


def test_droplet_creation_is_create_only_and_name_guarded() -> None:
    text = _role("droplet")
    assert "community.digitalocean.digital_ocean_droplet" in text
    assert "state: present" in text
    assert "state: absent" not in text
    assert "dalfk-ng" in text
    assert "tags:" in text
    # Only droplets carrying the tag are ever referenced.
    assert "selectattr('tags', 'contains', dalfk_tag)" in text
    # A same-named, untagged droplet is somebody else's: abort, never touch.
    assert "already exists" in text.lower()
    assert "fail:" in text
    # The guard runs before the create call.
    assert text.index("already exists") < text.index("digital_ocean_droplet:")
    # Redeploy reuses only the droplet this playbook tagged.
    assert "reusing" in text.lower()


def test_the_do_token_contract_is_documented_and_create_only() -> None:
    assert "droplet: create" in PROVISION_EXAMPLE
    assert "droplet: read" in PROVISION_EXAMPLE
    assert "ssh_key: read" in PROVISION_EXAMPLE
    assert "DELETE IS DELIBERATELY NOT GRANTED" in PROVISION_EXAMPLE
    assert "revoke" in PROVISION_EXAMPLE.lower()
    # No credential value is committed.
    token_line = next(
        line for line in PROVISION_EXAMPLE.splitlines() if line.startswith("DO_API_TOKEN=")
    )
    assert token_line.strip() == "DO_API_TOKEN="


def test_ssh_is_hardened_and_the_firewall_is_up() -> None:
    text = _role("hardening")
    assert "PasswordAuthentication no" in text
    assert "PermitRootLogin prohibit-password" in text
    assert "PubkeyAuthentication yes" in text
    assert "ufw" in text
    for port in ("22", "80", "443"):
        assert f'"{port}"' in text or f"'{port}'" in text or f"port: {port}" in text


def test_swap_and_builder_memory_controls_are_load_bearing() -> None:
    text = _role("docker")
    assert "/swapfile" in text
    assert "4G" in text or "4096" in text
    assert "mkswap" in text
    assert "swapon" in text
    assert "vm.swappiness" in text
    # The swap is persistent across reboots.
    assert "fstab" in text


def test_stack_role_pulls_ghcr_runs_migrations_and_starts_the_builder() -> None:
    text = _role("stack")
    assert "ghcr.io" in text
    assert "docker login" in text
    assert "password-stdin" in text
    assert "no_log: true" in text
    assert "alembic upgrade head" in text
    assert "docker compose" in text
    assert "pull" in text
    # The final `up` starts the builder for the first on-droplet prerender.
    assert "up -d" in text


def test_ntfy_auth_database_and_orders_topic_acl_are_provisioned() -> None:
    script = (DEPLOY / "scripts" / "ntfy-provision.sh").read_text(encoding="utf-8")
    assert "ntfy user add" in script
    assert "ntfy access" in script
    assert "read-write" in script
    assert "ntfy token add" in script
    assert "orders" in script
    assert "chmod 600" in script

    # deny-all is the default; only the orders topic is opened to the device
    # user. The authenticated endpoints are the only ones Caddy exposes.
    assert "NTFY_AUTH_DEFAULT_ACCESS: deny-all" in COMPOSE
    assert "NTFY_AUTH_FILE" in COMPOSE
    assert "NTFY_AUTH_FILE" in (DEPLOY / "scripts" / "ntfy-provision.sh").read_text(
        encoding="utf-8"
    ) or "user.db" in (DEPLOY / "scripts" / "ntfy-provision.sh").read_text(
        encoding="utf-8"
    )


def test_seed_restore_imports_every_legacy_surface_exactly_once() -> None:
    text = _role("restore")
    for module in (
        "migration.import_legacy",
        "migration.import_media",
        "migration.import_authors",
        "migration.import_brand_media",
    ):
        assert module in text
    assert ".seeded" in text
    assert "dalfk_seed_enabled" in text
    # Re-runs skip the import; a fresh VPS does the full seed-restore.
    assert "stat:" in text
    assert "when:" in text


def test_ci_pushes_both_images_to_ghcr_after_the_gates() -> None:
    assert "packages: write" in CI
    assert "ghcr.io/" in CI
    assert "deploy/builder/Dockerfile" in CI
    assert "docker/login-action" in CI
    # Only a main-branch push publishes; pull requests stay build-only.
    assert "push: ${{ github.event_name == 'push'" in CI


def test_deploy_workflow_waits_for_ci_and_runs_ansible() -> None:
    assert "workflow_run:" in DEPLOY_WORKFLOW
    assert "CI" in DEPLOY_WORKFLOW
    assert "conclusion == 'success'" in DEPLOY_WORKFLOW
    assert "ansible-playbook" in DEPLOY_WORKFLOW
    assert "secrets.DO_API_TOKEN" in DEPLOY_WORKFLOW
    assert "secrets.DEPLOY_SSH_PRIVATE_KEY" in DEPLOY_WORKFLOW
    # A repo without deploy secrets must not fail every main push.
    assert "deploy_enabled" in DEPLOY_WORKFLOW


def test_one_command_owner_wrapper() -> None:
    script = DEPLOY / "scripts" / "deploy.sh"
    text = script.read_text(encoding="utf-8")
    assert "ansible-playbook" in text
    assert "site.yml" in text
    assert "provision.env" in text
    assert "ansible-galaxy collection install" in text
    assert os.access(script, os.X_OK), "deploy.sh must be executable"


def test_production_variables_are_documented_without_secrets() -> None:
    variables = set(re.findall(r"\$\{([A-Z0-9_]+)", COMPOSE))
    variables |= set(re.findall(r"(DALFK_[A-Z0-9_]+):", COMPOSE))
    variables |= set(re.findall(r"(NTFY_[A-Z0-9_]+):", COMPOSE))
    variables |= set(re.findall(r"(GF_[A-Z0-9_]+):", COMPOSE))
    assert variables
    for variable in sorted(variables):
        assert f"{variable}=" in ENV_EXAMPLE or f"{variable}=" in PROVISION_EXAMPLE, (
            f"{variable} is undocumented"
        )

    assert "DALFK_SECRET_KEY=replace-with-" in ENV_EXAMPLE
    assert "GRAFANA_ADMIN_PASSWORD=replace-with-" in ENV_EXAMPLE


def test_grafana_provisions_the_self_hosted_datasources() -> None:
    provisioning = DEPLOY / "grafana" / "provisioning" / "datasources"
    text = "\n".join(
        path.read_text(encoding="utf-8")
        for path in sorted(provisioning.rglob("*.yaml"))
    )
    assert "victoriametrics" in text
    assert "victorialogs" in text
    assert "prometheus" in text
    assert "uid: victoriametrics" in text
    assert "uid: victorialogs" in text
    # VictoriaLogs ships as a Grafana plugin; the image must install it.
    assert "victoriametrics-logs-datasource" in _service_block("grafana")


def test_grafana_dashboards_cover_the_health_contract() -> None:
    import json

    dashboards = DEPLOY / "grafana" / "provisioning" / "dashboards"
    provider = (dashboards / "dashboards.yaml").read_text(encoding="utf-8")
    assert "path: /etc/grafana/provisioning/dashboards/json" in provider

    dashboard = json.loads(
        (dashboards / "json" / "dalfk-health.json").read_text(encoding="utf-8")
    )
    assert dashboard["uid"] == "dalfk-health"
    assert dashboard["title"]
    rendered = json.dumps(dashboard, ensure_ascii=False)
    for metric in (
        "http_server_request_duration_seconds_count",
        "http_server_request_duration_seconds_bucket",
        "histogram_quantile",
        "dalfk_ingest_jobs",
        "dalfk_ingest_oldest_pending_seconds",
    ):
        assert metric in rendered, f"dashboard is missing {metric}"

    titles = [panel["title"] for panel in dashboard["panels"]]
    assert any("request rate" in title for title in titles)
    assert any("error rate" in title for title in titles)
    assert any("latency" in title for title in titles)
    assert any("ingest" in title for title in titles)
    # The error-log panel is severity-filtered over VictoriaLogs.
    assert "severity_text:error" in rendered


def test_grafana_alerts_notify_ntfy_and_email_for_the_required_faults() -> None:
    alerting = DEPLOY / "grafana" / "provisioning" / "alerting"
    rules = (alerting / "alert-rules.yaml").read_text(encoding="utf-8")

    for uid in (
        "dalfk-error-rate",
        "dalfk-latency-p95",
        "dalfk-backup-stale",
    ):
        assert uid in rules
    # Error-rate and latency thresholds are real expressions, not placeholders.
    assert "http_response_status_code=~\"5..\"" in rules
    assert "histogram_quantile(0.95" in rules
    assert "dalfk_backup_last_success_timestamp_seconds" in rules
    # One contact point carries both channels and all rules use it.
    assert rules.count("receiver: dalfk-alerts") == rules.count("notification_settings:")
    assert "noDataState: OK" in rules


def test_alert_contact_points_are_templated_with_the_generated_ntfy_token() -> None:
    template = (
        DEPLOY
        / "ansible"
        / "roles"
        / "stack"
        / "templates"
        / "grafana"
        / "contact-points.yaml.j2"
    ).read_text(encoding="utf-8")

    assert "name: dalfk-alerts" in template
    assert "type: webhook" in template
    assert "http://ntfy:80/orders" in template
    assert "authorization_credentials: \"{{ dalfk_ntfy_token }}\"" in template
    assert "type: email" in template
    assert "{{ dalfk_alert_email }}" in template

    stack = _role("stack")
    assert "contact-points.yaml.j2" in stack
    assert "ntfy-orders-token" in stack
    assert "--force-recreate grafana" in stack


def test_compose_wires_otlp_exporters_and_grafana_smtp() -> None:
    app = _service_block("app")
    assert "DALFK_OTEL_METRICS_ENDPOINT: http://victoriametrics:8428/opentelemetry/v1/metrics" in app
    assert "DALFK_OTEL_LOGS_ENDPOINT: http://victorialogs:9428/opentelemetry/v1/logs" in app

    grafana = _service_block("grafana")
    assert "GF_SMTP_ENABLED" in grafana
    assert "GF_SMTP_HOST" in grafana
    assert "GF_SMTP_FROM_ADDRESS" in grafana
    assert "GF_ALERTING_ENABLED" in grafana


def test_the_owner_runbook_documents_one_command() -> None:
    runbook = (REPO_ROOT / "docs" / "runbooks" / "production-deploy.md").read_text(
        encoding="utf-8"
    )
    assert "./deploy/scripts/deploy.sh" in runbook
    assert "provision.env" in runbook
    assert "revoke" in runbook.lower()
