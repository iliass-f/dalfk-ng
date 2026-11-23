"""Pre-launch load-test verdicts (Story 4.5).

The HTTP driver is deliberately thin (stdlib threads + urllib, no extra
runtime dependency); everything that decides pass/fail is pure and unit-tested:

* **pages** — Caddy's cached/prerendered surfaces, p95 ≤ 200 ms (NFR-4);
* **search** — ``/api/search`` on the full catalog, p95 ≤ 1 s (NFR-5);
* **coincidence** — pages stay within budget while a large-summary ingest and a
  full rebuild run together; zero OOM kills and both trigger phases must be
  proven. A failure here is the pre-authorized 2 GB bump signal, not a note.

Reports are JSON; :func:`render_markdown` turns one into the launch evidence
block attached to Story 4.6's checklist.
"""

from __future__ import annotations

import contextlib
import http.client
import math
import threading
import time
import urllib.parse
import urllib.request
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

PAGE_P95_MS = 200
SEARCH_P95_MS = 1_000
MAX_ERROR_RATE = 0.01
SCENARIOS = {
    "pages": {"thresholdMs": PAGE_P95_MS, "nfr": "NFR-4", "label": "prerendered pages"},
    "search": {"thresholdMs": SEARCH_P95_MS, "nfr": "NFR-5", "label": "/api/search"},
    "coincidence": {
        "thresholdMs": PAGE_P95_MS,
        "nfr": "NFR-4",
        "label": "pages during ingest × rebuild",
    },
}


class LoadTestError(Exception):
    """The run could not produce a verdict."""


@dataclass
class LoadResult:
    samples_ms: list[float]
    errors: int
    total: int
    duration_seconds: float
    started_at: str = field(
        default_factory=lambda: datetime.now(UTC).isoformat()
    )


def percentile(values: list[float], percentage: float) -> float | None:
    """Nearest-rank percentile (the convention k6/vegeta reports use)."""
    if not values:
        return None
    ordered = sorted(values)
    rank = max(1, math.ceil((percentage / 100) * len(ordered)))
    return float(ordered[rank - 1])


def build_report(
    scenario: str,
    result: LoadResult,
    *,
    trigger_exit: int | None = None,
    oom_kills: int | None = None,
    ingest_completed: bool | None = None,
    rebuild_completed: bool | None = None,
) -> dict[str, Any]:
    """Turn raw samples into the pass/fail gate for one scenario."""
    if scenario not in SCENARIOS:
        raise LoadTestError(f"unknown scenario: {scenario!r}")
    gate = SCENARIOS[scenario]

    p50 = percentile(result.samples_ms, 50)
    p95 = percentile(result.samples_ms, 95)
    p99 = percentile(result.samples_ms, 99)
    error_rate = (result.errors / result.total) if result.total else 0.0
    failed: list[str] = []

    if not result.samples_ms or result.total == 0:
        failed.append("no_samples")
    if error_rate > MAX_ERROR_RATE:
        failed.append("errors")
    if p95 is not None and p95 > gate["thresholdMs"]:
        failed.append("p95")

    if scenario == "coincidence":
        if trigger_exit != 0:
            failed.append("trigger")
        if oom_kills != 0:
            failed.append("oom")
        if ingest_completed is not True:
            failed.append("ingest")
        if rebuild_completed is not True:
            failed.append("rebuild")

    return {
        "scenario": scenario,
        "label": gate["label"],
        "nfr": gate["nfr"],
        "ok": not failed,
        "failed": failed,
        "startedAt": result.started_at,
        "durationSeconds": round(result.duration_seconds, 2),
        "totalRequests": result.total,
        "errors": result.errors,
        "errorRate": round(error_rate, 4),
        "p50Ms": _round(p50),
        "p95Ms": _round(p95),
        "p99Ms": _round(p99),
        "maxMs": _round(max(result.samples_ms) if result.samples_ms else None),
        "thresholdMs": gate["thresholdMs"],
        "concurrency": None,
        "triggerExit": trigger_exit,
        "oomKills": oom_kills,
        "ingestCompleted": ingest_completed,
        "rebuildCompleted": rebuild_completed,
    }


def _round(value: float | None) -> float | None:
    return None if value is None else round(value, 1)


def render_markdown(report: dict[str, Any]) -> str:
    verdict = "PASS" if report.get("ok") else "FAIL"
    failed = report.get("failed") or []
    reason = "—" if not failed else ", ".join(str(item) for item in failed)
    lines = [
        f"### Load test — {report.get('label')} ({report.get('scenario')})",
        "",
        "| Gate | NFR | p95 budget | Measured p95 | Errors | Verdict |",
        "| --- | --- | --- | --- | --- | --- |",
        (
            f"| {report.get('label')} | {report.get('nfr')} | "
            f"{report.get('thresholdMs')} ms | {report.get('p95Ms')} ms | "
            f"{report.get('errorRate')} | **{verdict}** |"
        ),
        "",
        f"- Started: {report.get('startedAt')}",
        f"- Requests: {report.get('totalRequests')} over {report.get('durationSeconds')} s",
        f"- p50 / p95 / p99 / max: {report.get('p50Ms')} / {report.get('p95Ms')} / "
        f"{report.get('p99Ms')} / {report.get('maxMs')} ms",
    ]
    if report.get("scenario") == "coincidence":
        lines.extend(
            [
                f"- Trigger exit: {report.get('triggerExit')}",
                f"- OOM kills: {report.get('oomKills')}",
                f"- Ingest completed: {report.get('ingestCompleted')}",
                f"- Rebuild completed: {report.get('rebuildCompleted')}",
            ]
        )
    lines.extend(["", f"Failed gates: {reason}", ""])
    return "\n".join(lines)


# ── The thin HTTP driver ─────────────────────────────────────────────────

Fetch = Callable[[str, float], int]


def _urllib_fetch(url: str, timeout: float) -> int:
    request = urllib.request.Request(
        url, headers={"User-Agent": "dalfk-ng-loadtest/1.0", "Accept-Encoding": "gzip"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        response.read()
        return int(response.status)


class _KeepAliveHTTPSClient:
    """One persistent TLS connection per driver thread.

    A fresh TCP+TLS handshake per request is not how visitors browse:
    browsers reuse connections, and the per-request handshake CPU on both
    sides (client and edge) serializes a 100-worker driver long before the
    server under test is the bottleneck. This client keeps one
    ``http.client.HTTPSConnection`` alive per thread and reconnects only
    when the server closed it.
    """

    def __init__(self) -> None:
        self._local = threading.local()

    def fetch(self, url: str, timeout: float) -> int:
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https":
            raise LoadTestError("the keep-alive driver speaks https only")
        host = parsed.hostname or ""
        port = parsed.port or 443
        conn: http.client.HTTPSConnection | None = getattr(
            self._local, "conn", None
        )
        if conn is None or conn.host != host or conn.port != port:
            conn = http.client.HTTPSConnection(host, port, timeout=timeout)
            self._local.conn = conn
        path = parsed.path or "/"
        if parsed.query:
            path = f"{path}?{parsed.query}"
        try:
            conn.request(
                "GET",
                path,
                headers={
                    "User-Agent": "dalfk-ng-loadtest/1.0",
                    "Accept-Encoding": "gzip",
                    "Connection": "keep-alive",
                },
            )
            response = conn.getresponse()
            status = int(response.status)
            response.read()
            return status
        except (http.client.HTTPException, OSError):
            # The server may close an idle keep-alive connection between
            # requests; reconnect once and let the retry surface real
            # failures instead of masking them.
            with contextlib.suppress(Exception):
                conn.close()
            self._local.conn = None
            raise


def run_http_load(
    urls: list[str],
    *,
    concurrency: int = 100,
    duration_seconds: float = 20.0,
    timeout: float = 10.0,
    fetch: Fetch | None = None,
) -> LoadResult:
    """Drive ``urls`` from ``concurrency`` workers until the deadline.

    Each worker owns its timings, so the sampler needs no lock; the combined
    result is the same nearest-rank verdict the gate documents. The default
    fetcher keeps one connection alive per worker (browsing-realistic); pass
    ``fetch=_urllib_fetch`` for the fresh-connection-per-request driver.
    """
    if not urls:
        raise LoadTestError("no URLs to load")
    if concurrency < 1 or duration_seconds <= 0:
        raise LoadTestError("concurrency and duration must be positive")

    if fetch is None:
        fetch = _KeepAliveHTTPSClient().fetch

    started = time.monotonic()
    deadline = started + duration_seconds

    def worker() -> tuple[list[float], int, int]:
        samples: list[float] = []
        errors = 0
        total = 0
        index = 0
        while time.monotonic() < deadline:
            url = urls[index % len(urls)]
            index += 1
            before = time.perf_counter()
            try:
                status = fetch(url, timeout)
                if status >= 400:
                    errors += 1
            except Exception:  # noqa: BLE001 - a failed request is data
                errors += 1
            samples.append((time.perf_counter() - before) * 1000)
            total += 1
        return samples, errors, total

    with ThreadPoolExecutor(max_workers=concurrency) as pool:
        futures = [pool.submit(worker) for _ in range(concurrency)]
        samples: list[float] = []
        errors = 0
        total = 0
        for future in futures:
            worker_samples, worker_errors, worker_total = future.result()
            samples.extend(worker_samples)
            errors += worker_errors
            total += worker_total

    elapsed = time.monotonic() - started
    return LoadResult(
        samples_ms=samples,
        errors=errors,
        total=total,
        duration_seconds=elapsed,
        started_at=datetime.now(UTC).isoformat(),
    )
