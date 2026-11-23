"""Story 4.5 — pre-launch load-test statistics and pass/fail gates.

The load generator itself is a thin thread-pool HTTP driver; the verdict lives
in pure functions so the launch gates are reproducible:

* cached/prerendered pages: p95 ≤ 200 ms (NFR-4);
* ``/api/search``: p95 ≤ 1 s (NFR-5);
* during the dangerous coincidence (large-summary ingest × full rebuild):
  pages stay within budget, zero OOM kills, and the trigger exits cleanly —
  otherwise the pre-authorized 2 GB bump fires at the flip gate.
"""

from __future__ import annotations

from typing import Any

import pytest
from app.services import loadtest


def _samples(*values: float) -> list[float]:
    return list(values)


def test_percentile_uses_nearest_rank() -> None:
    values = [float(number) for number in range(1, 101)]

    assert loadtest.percentile(values, 50) == 50.0
    assert loadtest.percentile(values, 95) == 95.0
    assert loadtest.percentile(values, 99) == 99.0
    assert loadtest.percentile([], 95) is None


def test_pages_gate_passes_below_200ms() -> None:
    report = loadtest.build_report(
        "pages",
        loadtest.LoadResult(
            samples_ms=_samples(40, 80, 120, 180),
            errors=0,
            total=4,
            duration_seconds=10,
            started_at="2026-11-23T10:00:00+00:00",
        ),
    )

    assert report["ok"] is True
    assert report["p95Ms"] == 180
    assert report["thresholdMs"] == 200
    assert report["failed"] == []


def test_pages_gate_fails_above_200ms() -> None:
    report = loadtest.build_report(
        "pages",
        loadtest.LoadResult(
            samples_ms=_samples(100, 150, 220),
            errors=0,
            total=3,
            duration_seconds=10,
            started_at="2026-11-23T10:00:00+00:00",
        ),
    )

    assert report["ok"] is False
    assert "p95" in report["failed"]


def test_search_gate_uses_the_one_second_budget() -> None:
    passing = loadtest.build_report(
        "search",
        loadtest.LoadResult(
            samples_ms=_samples(300, 700, 950),
            errors=0,
            total=3,
            duration_seconds=10,
            started_at="2026-11-23T10:00:00+00:00",
        ),
    )
    failing = loadtest.build_report(
        "search",
        loadtest.LoadResult(
            samples_ms=_samples(300, 900, 1_200),
            errors=0,
            total=3,
            duration_seconds=10,
            started_at="2026-11-23T10:00:00+00:00",
        ),
    )

    assert passing["ok"] is True
    assert passing["thresholdMs"] == 1_000
    assert failing["ok"] is False


def test_error_rate_above_one_percent_fails() -> None:
    report = loadtest.build_report(
        "pages",
        loadtest.LoadResult(
            samples_ms=_samples(10, 20, 30),
            errors=2,
            total=20,
            duration_seconds=10,
            started_at="2026-11-23T10:00:00+00:00",
        ),
    )

    assert report["ok"] is False
    assert report["errorRate"] == 0.1
    assert "errors" in report["failed"]


def test_coincidence_requires_clean_trigger_and_zero_oom_kills() -> None:
    base: dict[str, Any] = dict(
        samples_ms=_samples(80, 120, 160),
        errors=0,
        total=3,
        duration_seconds=20,
        started_at="2026-11-23T10:00:00+00:00",
    )

    clean = loadtest.build_report(
        "coincidence",
        loadtest.LoadResult(**base),
        trigger_exit=0,
        oom_kills=0,
        ingest_completed=True,
        rebuild_completed=True,
    )
    oom = loadtest.build_report(
        "coincidence",
        loadtest.LoadResult(**base),
        trigger_exit=0,
        oom_kills=1,
        ingest_completed=True,
        rebuild_completed=True,
    )
    trigger = loadtest.build_report(
        "coincidence",
        loadtest.LoadResult(**base),
        trigger_exit=2,
        oom_kills=0,
        ingest_completed=True,
        rebuild_completed=True,
    )
    missing_evidence = loadtest.build_report(
        "coincidence",
        loadtest.LoadResult(**base),
        trigger_exit=0,
        oom_kills=0,
        ingest_completed=False,
        rebuild_completed=False,
    )

    assert clean["ok"] is True
    assert oom["ok"] is False and "oom" in oom["failed"]
    assert trigger["ok"] is False and "trigger" in trigger["failed"]
    assert missing_evidence["ok"] is False
    assert "ingest" in missing_evidence["failed"]
    assert "rebuild" in missing_evidence["failed"]


def test_empty_samples_is_an_honest_failure_not_a_crash() -> None:
    report = loadtest.build_report(
        "pages",
        loadtest.LoadResult(
            samples_ms=[],
            errors=0,
            total=0,
            duration_seconds=0,
            started_at="2026-11-23T10:00:00+00:00",
        ),
    )

    assert report["ok"] is False
    assert report["p95Ms"] is None
    assert "no_samples" in report["failed"]


def test_markdown_evidence_carries_the_gates_and_verdict() -> None:
    report = loadtest.build_report(
        "pages",
        loadtest.LoadResult(
            samples_ms=_samples(60, 90, 150),
            errors=0,
            total=3,
            duration_seconds=10,
            started_at="2026-11-23T10:00:00+00:00",
        ),
    )

    markdown = loadtest.render_markdown(report)

    assert "NFR-4" in markdown
    assert "p95" in markdown
    assert "PASS" in markdown
    assert "200" in markdown


def test_unknown_scenario_is_rejected() -> None:
    with pytest.raises(loadtest.LoadTestError):
        loadtest.build_report(
            "bogus",
            loadtest.LoadResult(
                samples_ms=[1.0],
                errors=0,
                total=1,
                duration_seconds=1,
                started_at="2026-11-23T10:00:00+00:00",
            ),
        )


def test_http_driver_samples_latencies_and_4xx_errors() -> None:
    calls = {"count": 0}

    def fake_fetch(_url: str, _timeout: float) -> int:
        calls["count"] += 1
        # A throttled 429 must never masquerade as a fast successful search.
        return 429 if calls["count"] % 4 == 0 else 200

    result = loadtest.run_http_load(
        ["http://shop.example/"],
        concurrency=2,
        duration_seconds=0.05,
        fetch=fake_fetch,
    )

    assert result.total >= 2
    assert len(result.samples_ms) == result.total
    assert result.errors >= 1
    assert all(sample >= 0 for sample in result.samples_ms)


def test_http_driver_refuses_an_empty_target() -> None:
    with pytest.raises(loadtest.LoadTestError):
        loadtest.run_http_load([], concurrency=1, duration_seconds=0.1)
