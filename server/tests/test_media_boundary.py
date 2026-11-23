"""Architecture guard: the pipeline is the only writer of the media volume.

A future route that "just saves the upload" would silently break DR-1 while all
the functional tests still pass. This test walks the application AST and fails
on any file write outside the storage module (plus the Ghostscript temp files,
which never touch the served tree). It also pins which modules may construct or
change an ``IngestJob``, preserving the one-writer status discipline.
"""

from __future__ import annotations

import ast
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parents[1] / "app"

# storage.py owns atomic writes into the media root. pdfs.py writes only into
# an ephemeral system temp directory for the Ghostscript pass.
# The two one-shot account CLIs write only an operator-supplied enrollment QR
# file, never the media volume.
ALLOWED_WRITE_MODULES = {
    "server/app/services/media/storage.py",
    "server/app/services/media/pdfs.py",
    "server/app/bootstrap_owner.py",
    "server/app/create_staff.py",
    # The cutover freeze sentinel is a data-volume flag, never a media asset.
    "server/app/services/freeze.py",
    # Story 4.3: the ops backup/restore path writes the backup volume and, on
    # a confirmed disaster restore, replaces the media tree from a verified
    # archive. It is never an ingest path — staff uploads still go through
    # storage.py, and no route can call this service.
    "server/app/services/backup.py",
    # Story 4.5: the load CLI writes operator-chosen JSON/Markdown reports,
    # never the media volume.
    "server/app/loadtest.py",
}
WRITE_METHODS = {
    "write_bytes",
    "write_text",
    "replace",
    "move",
    "copy",
    "copy2",
    "copyfile",
    "copytree",
}
WRITE_MODES = ("w", "a", "x", "+")


def _module_name(path: Path) -> str:
    return f"server/app/{path.relative_to(APP_ROOT).as_posix()}"


def _write_calls(tree: ast.AST) -> list[str]:
    findings: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr in WRITE_METHODS:
            owner = ast.unparse(func.value)
            findings.append(f"{owner}.{func.attr}")
        if isinstance(func, ast.Name) and func.id == "open":
            modes = [
                arg.value
                for arg in node.args[1:2]
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str)
            ]
            modes += [
                keyword.value.value
                for keyword in node.keywords
                if keyword.arg == "mode"
                and isinstance(keyword.value, ast.Constant)
                and isinstance(keyword.value.value, str)
            ]
            if any(mode.startswith(WRITE_MODES) for mode in modes):
                findings.append(f"open({modes[0]!r})")
    return findings


def test_no_module_outside_storage_writes_files() -> None:
    violations: list[str] = []
    for path in sorted(APP_ROOT.rglob("*.py")):
        module = _module_name(path)
        if module in ALLOWED_WRITE_MODULES:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for call in _write_calls(tree):
            violations.append(f"{module}: {call}")
    assert violations == [], f"media writes must go through storage.py: {violations}"


def test_routes_never_touch_storage_directly() -> None:
    for path in sorted((APP_ROOT / "routers").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        for forbidden in ("atomic_write", "media_root", "services.media.storage"):
            assert forbidden not in text, f"{path.name} bypasses the ingest pipeline: {forbidden}"


def test_ingest_jobs_status_is_owned_by_the_runner() -> None:
    allowed = {
        "server/app/models/__init__.py",
        "server/app/models/ingest.py",
        "server/app/services/media/jobs.py",
        # Story 4.2: read-only observability gauges; never constructs/changes.
        "server/app/services/media/health.py",
        # Story 4.5: the load fixture submits through submit_ingest_job and
        # only reads the job's status while it waits; it never writes status.
        "server/app/loadtest_fixture.py",
    }
    offenders: list[str] = []
    for path in sorted(APP_ROOT.rglob("*.py")):
        module = _module_name(path)
        if module in allowed:
            continue
        if "IngestJob" in path.read_text(encoding="utf-8"):
            offenders.append(module)
    assert offenders == [], f"only the runner may construct/change ingest jobs: {offenders}"
