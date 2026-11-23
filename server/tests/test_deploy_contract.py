"""Contract tests for the checked-in deployment skeleton (Story 1.1).

These are deliberately text-level assertions against the source of truth
(Caddyfile, compose file, .env.example) rather than rendered behaviour: the
security-header set is declared once at the proxy and must never silently
disappear, and every compose variable must remain documented.
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CADDYFILE = (REPO_ROOT / "deploy" / "Caddyfile").read_text(encoding="utf-8")
# Story 4.1: the site directives (headers/CSP, routes, caching) live once in
# the shared snippet imported by both the dev and production Caddyfiles.
SITE_CADDYFILE = (REPO_ROOT / "deploy" / "caddy" / "site.caddy").read_text(
    encoding="utf-8"
)
CADDY = CADDYFILE + "\n" + SITE_CADDYFILE
COMPOSE = (REPO_ROOT / "deploy" / "compose.dev.yaml").read_text(encoding="utf-8")
ENV_EXAMPLE = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")

# Story 1.12 — the amended CSP (architecture "Transport & security headers",
# 2026-11-23). React Router 7's prerender ships per-page hydration data as
# inline scripts, so script-src must carry 'unsafe-inline' beside 'self'.
# Every other directive is deliberately byte-identical to the Story-1.1 set.
CSP_DIRECTIVES = {
    "default-src": "'self'",
    "base-uri": "'self'",
    "form-action": "'self'",
    "object-src": "'none'",
    "frame-ancestors": "'self'",
    "frame-src": "'self'",
    "img-src": "'self' data: blob:",
    "font-src": "'self'",
    "style-src": "'self' 'unsafe-inline'",
    "script-src": "'self' 'unsafe-inline'",
    "worker-src": "'self' blob:",
    "connect-src": "'self'",
}
AMENDED_CSP = "; ".join(f"{name} {value}" for name, value in CSP_DIRECTIVES.items())

REQUIRED_HEADERS = {
    "Strict-Transport-Security": "max-age=31536000",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "Content-Security-Policy": AMENDED_CSP,
}


def test_security_headers_are_set_at_the_proxy() -> None:
    for header, value in REQUIRED_HEADERS.items():
        assert header in CADDY, f"missing {header} in the Caddy config"
        assert value in CADDY, f"unexpected {header} value in the Caddy config"


def test_csp_amendment_carries_a_dated_justification() -> None:
    assert "2026-11-23" in CADDY, "the CSP amendment must record its decision date"
    assert "hydration" in CADDY.lower(), (
        "the comment must name the RR7 hydration reason for 'unsafe-inline'"
    )
    assert "script-src 'self' 'unsafe-inline'" in CADDY


def test_every_declared_csp_matches_the_amended_policy() -> None:
    """Production templates may grow, but their CSP must never drift.

    The architecture declares one policy set at the proxy. This walks the
    checked-in deploy tree so a future staging/prod template cannot quietly
    reintroduce the blocking ``script-src 'self'`` policy.
    """
    policy_pattern = re.compile(r"Content-Security-Policy\s+\"?([^\"\n]+)")
    deploy_files = [
        path
        for path in (REPO_ROOT / "deploy").rglob("*")
        if path.is_file() and path.suffix in {".yaml", ".yml", ".caddy", ".conf"}
    ] + [REPO_ROOT / "deploy" / "Caddyfile"]

    declared = 0
    for path in deploy_files:
        text = path.read_text(encoding="utf-8")
        for policy in policy_pattern.findall(text):
            declared += 1
            assert policy.strip() == AMENDED_CSP, (
                f"{path.relative_to(REPO_ROOT)} declares a drifting CSP"
            )
    assert declared >= 1, "no CSP declaration found under deploy/"


def test_the_dev_stack_emits_the_checked_in_caddyfile() -> None:
    """compose.dev.yaml is the local prod-like stack; it must serve this policy."""
    assert "./Caddyfile:/etc/caddy/Caddyfile:ro" in COMPOSE
    assert "./caddy/site.caddy:/etc/caddy/site.caddy:ro" in COMPOSE


def test_api_and_admin_are_noindexed() -> None:
    api_block = re.search(r"@api path /api/\*.*?\n\t\}", CADDY, re.DOTALL)
    admin_block = re.search(r"@admin path /admin /admin/\*.*?\n\t\}", CADDY, re.DOTALL)

    assert api_block, "Caddyfile must route /api/*"
    assert admin_block, "Caddyfile must route /admin and /admin/*"
    assert 'X-Robots-Tag "noindex"' in api_block.group(0)
    assert 'X-Robots-Tag "noindex"' in admin_block.group(0)


def test_caddy_is_the_static_file_server_of_record() -> None:
    assert "file_server" in CADDY
    assert "root * /srv/web-static" in CADDY
    assert "reverse_proxy app:8000" in CADDY
    # TLS is the one deliberate difference: dev uses Caddy's local CA.
    assert "tls internal" in CADDYFILE


def test_internal_api_is_never_exposed_by_the_proxy() -> None:
    internal_block = re.search(
        r"@internal path /api/internal/\*.*?\n\t\}", CADDY, re.DOTALL
    )
    assert internal_block, "Caddyfile must answer /api/internal/* before the proxy"
    block = internal_block.group(0)
    assert 'respond "Not Found" 404' in block
    assert "reverse_proxy" not in block
    # The prefix is matched before the /api/* proxy rule.
    assert CADDY.index("/api/internal/*") < CADDY.index("@api path /api/*")


def test_static_caching_follows_the_rebuild_contract() -> None:
    assets_block = re.search(r"handle /assets/\*.*?\n\t\}", CADDY, re.DOTALL)
    html_block = re.search(r"\n\thandle \{.*?\n\t\}", CADDY, re.DOTALL)

    assert assets_block, "Caddyfile must special-case hashed assets"
    assert "max-age=31536000, immutable" in assets_block.group(0)
    assert html_block, "Caddyfile must serve the HTML fallback"
    assert "max-age=60, must-revalidate" in html_block.group(0)
    assert "file_server" in html_block.group(0)


def test_builder_is_a_long_running_debounced_service() -> None:
    builder_block = re.search(r"\n  builder:\n.*?\n\n", COMPOSE, re.DOTALL)

    assert builder_block, "compose must define the builder service"
    block = builder_block.group(0)
    assert "deploy/builder/Dockerfile" in block
    assert "DALFK_INTERNAL_API_TOKEN" in block
    assert "restart: unless-stopped" in block
    assert "service_completed_successfully" not in block


def test_media_is_served_immutably_from_the_hash_versioned_volume() -> None:
    media_block = re.search(r"handle_path /media/\*.*?\n\t\}", CADDY, re.DOTALL)

    assert media_block, "Caddyfile must serve /media/* from the pipeline volume"
    assert "root * /media" in media_block.group(0)
    assert "immutable" in media_block.group(0)
    assert "max-age=31536000" in media_block.group(0)


def test_ghostscript_is_installed_in_the_runtime_image() -> None:
    dockerfile = (REPO_ROOT / "deploy" / "Dockerfile").read_text(encoding="utf-8")

    assert "ghostscript" in dockerfile


def test_compose_starts_app_caddy_and_builder() -> None:
    for service in ("app:", "caddy:", "builder:"):
        assert f"\n  {service}" in COMPOSE


def test_every_compose_variable_is_documented() -> None:
    variables = set(re.findall(r"\$\{([A-Z0-9_]+)", COMPOSE))
    variables |= set(re.findall(r"(DALFK_[A-Z0-9_]+):", COMPOSE))

    assert variables, "compose file unexpectedly has no variables"
    for variable in sorted(variables):
        assert f"{variable}=" in ENV_EXAMPLE, f"{variable} is undocumented in .env.example"


def test_env_example_commits_no_secret() -> None:
    secret_line = next(line for line in ENV_EXAMPLE.splitlines() if line.startswith("DALFK_SECRET_KEY="))
    value = secret_line.split("=", 1)[1]

    assert value.startswith("replace-with-")
    assert not re.fullmatch(r"[0-9a-fA-F]{32,}", value)
