"""Load-test CLI (Story 4.5): ``python -m app.loadtest <scenario>``.

Run it from the repository checkout against the production-shaped stack (the
rehearsal droplet or a local Compose stack):

    uv run --directory server python -m app.loadtest pages \
        --base-url https://shop.example --concurrency 100 --duration 30

The JSON report goes to stdout (and optionally ``--json-out``/``--markdown-out``
for the launch evidence). Exit 0 means every gate passed; exit 1 is a real
launch-gate failure. The fixture/trigger pair for the coincidence scenario is
``app.loadtest_fixture`` + ``deploy/scripts/loadtest-trigger.sh``.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import threading
import time
import urllib.parse
from pathlib import Path

from app.services import loadtest, monitoring

DEFAULT_QUERIES = [
    "القانون المدني",
    "قانون الشغل",
    "مدونة الأسرة",
    "القانون التجاري",
    "المسطرة الجنائية",
]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.loadtest",
        description="Pre-launch load gates: pages (NFR-4), search (NFR-5), coincidence.",
    )
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--base-url", required=True, help="public origin to hit")
    common.add_argument("--concurrency", type=int, default=100)
    common.add_argument("--duration", type=float, default=20.0)
    common.add_argument("--json-out", type=Path, default=None)
    common.add_argument("--markdown-out", type=Path, default=None)

    subparsers = parser.add_subparsers(dest="command", required=True)

    pages = subparsers.add_parser("pages", parents=[common])
    pages.add_argument("--url", action="append", default=[])
    pages.add_argument("--page-limit", type=int, default=30)

    search = subparsers.add_parser("search", parents=[common])
    search.add_argument("--query", action="append", default=[])

    coincidence = subparsers.add_parser("coincidence", parents=[common])
    coincidence.add_argument("--url", action="append", default=[])
    coincidence.add_argument(
        "--trigger-command",
        required=True,
        help="command that enqueues the large ingest + rebuild and prints evidence JSON",
    )
    coincidence.add_argument(
        "--oom-command",
        required=True,
        help="command that prints the number of OOM-killed app/builder containers",
    )
    coincidence.add_argument(
        "--trigger-timeout",
        type=float,
        default=900.0,
        help="how long to wait for the trigger's ingest + rebuild evidence",
    )
    coincidence.add_argument("--trigger-delay", type=float, default=2.0)

    format_command = subparsers.add_parser(
        "format", help="render a saved JSON report as launch-checklist markdown"
    )
    format_command.add_argument("--input", type=Path, required=True)
    return parser


def _discover_page_urls(base: str, limit: int) -> list[str]:
    base = base.rstrip("/")
    urls = [f"{base}/", f"{base}/catalog"]
    try:
        sitemap = monitoring.fetch_text(f"{base}/sitemap.xml")
    except Exception:  # noqa: BLE001 - the two core surfaces still get loaded
        return urls
    for match in re.findall(r"<loc>\s*(.*?)\s*</loc>", sitemap):
        if not match.startswith(base):
            continue
        if match not in urls:
            urls.append(match)
        if len(urls) >= limit:
            break
    return urls


def _search_urls(base: str, queries: list[str]) -> list[str]:
    base = base.rstrip("/")
    return [
        f"{base}/api/search?{urllib.parse.urlencode({'q': query})}"
        for query in queries
    ]


def _run_trigger(
    command: str,
    delay: float,
    evidence: dict[str, object],
    timeout: float,
) -> None:
    time.sleep(max(0.0, delay))
    try:
        completed = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        evidence["exit"] = completed.returncode
        evidence["stdout"] = completed.stdout
        evidence["stderr"] = completed.stderr[-2000:]
    except subprocess.TimeoutExpired:
        evidence["exit"] = -1
        evidence["stdout"] = ""
        evidence["stderr"] = f"trigger timed out after {timeout}s"
    except Exception as exc:  # noqa: BLE001 - a failed trigger is a gate failure
        evidence["exit"] = -1
        evidence["stdout"] = ""
        evidence["stderr"] = str(exc)


def _parse_evidence(stdout: str) -> dict[str, object]:
    """Read the trigger's last JSON object (the fixture/trigger contract)."""
    for line in reversed(stdout.splitlines()):
        candidate = line.strip()
        if not candidate.startswith("{"):
            continue
        try:
            payload = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            return payload
    return {}


def _read_oom_kills(command: str) -> int | None:
    try:
        completed = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except Exception:  # noqa: BLE001 - absent evidence fails the gate
        return None
    if completed.returncode != 0:
        return None
    numbers = re.findall(r"\b(\d+)\b", completed.stdout)
    return int(numbers[-1]) if numbers else None


def _write_outputs(report: dict[str, object], arguments: argparse.Namespace) -> None:
    if arguments.json_out:
        arguments.json_out.parent.mkdir(parents=True, exist_ok=True)
        arguments.json_out.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    if arguments.markdown_out:
        arguments.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        arguments.markdown_out.write_text(
            loadtest.render_markdown(report), encoding="utf-8"
        )


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)

    if arguments.command == "format":
        payload = json.loads(arguments.input.read_text(encoding="utf-8"))
        print(loadtest.render_markdown(payload))
        return 0 if payload.get("ok") else 1

    if arguments.command == "pages":
        urls = arguments.url or _discover_page_urls(
            arguments.base_url, arguments.page_limit
        )
        scenario = "pages"
    elif arguments.command == "search":
        urls = _search_urls(arguments.base_url, arguments.query or DEFAULT_QUERIES)
        scenario = "search"
    elif arguments.command == "coincidence":
        urls = arguments.url or _discover_page_urls(arguments.base_url, 30)
        scenario = "coincidence"
    else:  # pragma: no cover - argparse rejects unknown commands
        return 2

    trigger_evidence: dict[str, object] = {}
    trigger_thread: threading.Thread | None = None
    if scenario == "coincidence":
        trigger_thread = threading.Thread(
            target=_run_trigger,
            args=(
                arguments.trigger_command,
                arguments.trigger_delay,
                trigger_evidence,
                arguments.trigger_timeout,
            ),
            daemon=True,
        )
        trigger_thread.start()

    result = loadtest.run_http_load(
        urls,
        concurrency=arguments.concurrency,
        duration_seconds=arguments.duration,
    )

    trigger_exit: int | None = None
    oom_kills: int | None = None
    ingest_completed: bool | None = None
    rebuild_completed: bool | None = None
    if scenario == "coincidence":
        if trigger_thread is not None:
            trigger_thread.join(timeout=arguments.trigger_timeout + 30)
        exit_value = trigger_evidence.get("exit")
        trigger_exit = exit_value if isinstance(exit_value, int) else -1
        evidence = _parse_evidence(str(trigger_evidence.get("stdout", "")))
        ingest_completed = evidence.get("ingestCompleted") is True
        rebuild_completed = evidence.get("rebuildCompleted") is True
        oom_kills = _read_oom_kills(arguments.oom_command)

    report = loadtest.build_report(
        scenario,
        result,
        trigger_exit=trigger_exit,
        oom_kills=oom_kills,
        ingest_completed=ingest_completed,
        rebuild_completed=rebuild_completed,
    )
    report["concurrency"] = arguments.concurrency
    report["tapUnits"] = len(urls)
    _write_outputs(report, arguments)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
