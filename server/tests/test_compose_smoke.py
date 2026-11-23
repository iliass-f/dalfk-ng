"""Story 1.13 — the compose-smoke gate is mechanical, not a convention.

Three bugs passed CI while broken behind Caddy: the Docker pair, the legacy
301 pattern, and the CSP/hydration block. These tests pin the script that
exists to catch that class: it must boot the real stack (Caddy + app +
builder), seed a fresh volume, run the Story-1.12 hydration probe, keep a
five-minute budget, and fail the CI job.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "deploy" / "scripts" / "compose-smoke.sh"
CI = ROOT / ".github" / "workflows" / "ci.yml"

# Outside the CI job, the smoke is a manual command; keep the text assertions
# honest but not brittle about whitespace.
SCRIPT_TEXT = SCRIPT.read_text(encoding="utf-8") if SCRIPT.exists() else ""
CI_TEXT = CI.read_text(encoding="utf-8")


def _ci_job(name: str) -> str:
    match = re.search(
        rf"(?ms)^  {re.escape(name)}:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)",
        CI_TEXT,
    )
    return match.group(1) if match else ""


def test_compose_smoke_script_exists_and_is_executable() -> None:
    assert SCRIPT.is_file(), "deploy/scripts/compose-smoke.sh is missing"
    assert os.access(SCRIPT, os.X_OK), "compose-smoke.sh must be executable"
    assert SCRIPT_TEXT.startswith("#!/usr/bin/env bash")


def test_compose_smoke_script_parses() -> None:
    result = subprocess.run(
        ["bash", "-n", str(SCRIPT)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def test_header_names_the_three_strike_classes() -> None:
    header = SCRIPT_TEXT.split("set -", 1)[0].lower()
    assert "docker pair" in header, "name the Docker-pair strike"
    assert "301" in header, "name the legacy-301-pattern strike"
    assert "csp" in header, "name the CSP/hydration strike"
    assert "real stack" in header or "live stack" in header or "real compose" in header


def test_script_boots_the_real_stack_and_runs_the_probe() -> None:
    assert "deploy/compose.dev.yaml" in SCRIPT_TEXT
    assert "alembic upgrade head" in SCRIPT_TEXT
    assert "python -m app.seed" in SCRIPT_TEXT
    # Jacket fixtures: the probe needs a book with a jacket pair.
    assert "app.seed_demo_media" in SCRIPT_TEXT
    assert "apps/web/scripts/hydration-probe.mjs" in SCRIPT_TEXT
    assert "DALFK_PROBE_BASE_URL" in SCRIPT_TEXT


def test_script_is_repeatable_and_cleans_up() -> None:
    assert "--project-name" in SCRIPT_TEXT, "use an isolated Compose project"
    assert "down -v" in SCRIPT_TEXT, "remove the smoke volume after the run"
    assert "trap " in SCRIPT_TEXT and "EXIT" in SCRIPT_TEXT
    assert "logs" in SCRIPT_TEXT, "attach stack logs on failure"
    assert "--env-file" in SCRIPT_TEXT


def test_script_enforces_the_five_minute_budget() -> None:
    assert "SMOKE_BUDGET_SECONDS" in SCRIPT_TEXT
    assert "300" in SCRIPT_TEXT
    # The budget is measured, not just documented.
    assert re.search(r"if \[ .* -gt .*BUDGET", SCRIPT_TEXT), (
        "the script must compare the measured runtime against the budget"
    )


def test_ci_has_a_blocking_compose_smoke_job() -> None:
    job = _ci_job("compose-smoke")
    assert job, ".github/workflows/ci.yml must define a compose-smoke job"
    assert "deploy/scripts/compose-smoke.sh" in job
    assert "continue-on-error" not in job, "the compose-smoke job must block"
    assert "playwright install" in job, "the probe needs a browser in CI"
    assert "needs:" in job
