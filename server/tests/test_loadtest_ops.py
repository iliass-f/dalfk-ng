"""Story 4.5 — the pre-launch load-test operational contract.

The harness is checked-in source: a host wrapper around the in-repo load
generator, a fixture that creates the dangerous coincidence (large-summary
ingest × full rebuild) inside the production-shaped stack, the bilingual
runbook, and the launch checklist's pass/fail rows. These assertions keep the
gate honest — a load test that quietly stops measuring is worse than none.
"""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEPLOY = REPO_ROOT / "deploy"
SCRIPTS = DEPLOY / "scripts"
CHECKLIST = (SCRIPTS / "cutover-checklist.md").read_text(encoding="utf-8")


def _script(name: str) -> str:
    path = SCRIPTS / name
    assert path.exists(), f"{name} must live in deploy/scripts"
    return path.read_text(encoding="utf-8")


def test_loadtest_script_covers_pages_search_and_the_coincidence() -> None:
    script = _script("loadtest.sh")

    assert os.access(SCRIPTS / "loadtest.sh", os.X_OK)
    for command in ("pages)", "search)", "coincidence)"):
        assert command in script
    assert "python -m app.loadtest" in script
    assert "LOADTEST_BASE_URL" in script
    assert "LOADTEST_CONCURRENCY" in script
    assert "100" in script
    # The coincidence needs an external trigger and an OOM probe.
    assert "LOADTEST_TRIGGER_COMMAND" in script
    assert "LOADTEST_OOM_COMMAND" in script
    assert "NFR-4" in script
    assert "NFR-5" in script


def test_fixture_uses_the_real_media_pipeline_and_change_log() -> None:
    fixture = (
        REPO_ROOT / "server" / "app" / "loadtest_fixture.py"
    ).read_text(encoding="utf-8")

    assert "submit_ingest_job" in fixture
    assert "load_test_started" in fixture
    assert "change_log" in fixture
    assert "summary" in fixture.lower()
    assert "large" in fixture.lower()


def test_runbook_documents_thresholds_evidence_and_the_2gb_decision() -> None:
    text = (
        REPO_ROOT / "docs" / "runbooks" / "load-testing.md"
    ).read_text(encoding="utf-8")

    for token in (
        "100 concurrent",
        "p95",
        "200 ms",
        "1 s",
        "NFR-4",
        "NFR-5",
        "OOM",
        "2 GB",
        "rehearsal",
        "Story 4.6",
        "evidence",
    ):
        assert token in text, f"load-test runbook is missing {token!r}"


def test_launch_checklist_records_the_load_gates_as_pass_fail() -> None:
    for token in (
        "NFR-4",
        "NFR-5",
        "OOM",
        "2 GB",
        "load-test",
    ):
        assert token in CHECKLIST, f"launch checklist is missing {token!r}"
    # Not informational notes: the checklist must offer a verdict column.
    assert "Verdict" in CHECKLIST
    assert "✅" in CHECKLIST or "❌" in CHECKLIST
