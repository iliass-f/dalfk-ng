"""Story 4.4 — production check evaluation (Lighthouse, TLS grade, pdf.js pin).

The host cron calls ``python -m app.production_checks …`` inside the app
container. The network calls are thin; the judgement lives in pure functions so
these tests can feed fixture payloads and pin the budgets:

* weekly production Lighthouse: mobile performance ≥ 90, LCP ≤ 2.5 s and the
  ≤ 1 MB first-view transfer (NFR-1/2/3, the same gates as Story 1.11);
* TLS: an external SSL Labs-class grade of A or better after renewal (NFR-9);
* the pdf.js 2.16.x pin review against the NFR-15 device floor.
"""

from __future__ import annotations

import json
from typing import Any

import pytest
from app.services import monitoring


def _lighthouse_payload(
    *,
    score: float = 0.95,
    lcp: float = 1800.0,
    transfer: float = 600_000.0,
) -> dict[str, Any]:
    return {
        "lighthouseResult": {
            "categories": {"performance": {"score": score}},
            "audits": {
                "largest-contentful-paint": {"numericValue": lcp},
                "total-byte-weight": {"numericValue": transfer},
            },
        }
    }


def test_lighthouse_report_passes_inside_every_budget() -> None:
    report = monitoring.evaluate_lighthouse_report(
        "https://shop.example/", _lighthouse_payload()
    )

    assert report["ok"] is True
    assert report["performance"] == 95
    assert report["lcpMs"] == 1800
    assert report["transferBytes"] == 600_000
    assert report["failed"] == []


@pytest.mark.parametrize(
    ("payload", "reason"),
    [
        (_lighthouse_payload(score=0.7), "performance"),
        (_lighthouse_payload(lcp=3_100), "lcp"),
        (_lighthouse_payload(transfer=1_400_000), "transfer"),
    ],
)
def test_lighthouse_report_names_each_missed_budget(
    payload: dict[str, Any], reason: str
) -> None:
    report = monitoring.evaluate_lighthouse_report("https://shop.example/", payload)

    assert report["ok"] is False
    assert reason in report["failed"]


def test_lighthouse_report_is_honest_about_a_malformed_payload() -> None:
    with pytest.raises(monitoring.MonitoringError) as excinfo:
        monitoring.evaluate_lighthouse_report("https://shop.example/", {})

    assert excinfo.value.code == "invalid_report"


def test_lighthouse_fetch_requests_mobile_psi_with_the_key() -> None:
    seen: list[str] = []

    def fake_fetch(url: str, **_kwargs: Any) -> dict[str, Any]:
        seen.append(url)
        return _lighthouse_payload()

    report = monitoring.fetch_lighthouse_report(
        "https://shop.example/catalog",
        api_key="secret-key",
        fetch_json=fake_fetch,
    )

    assert report["ok"] is True
    assert "pagespeedonline" in seen[0]
    assert "strategy=mobile" in seen[0]
    assert "api_key" not in seen[0]  # the key is a query parameter, never a header echo
    assert "key=secret-key" in seen[0]
    assert "url=https%3A%2F%2Fshop.example%2Fcatalog" in seen[0]


def test_tls_grade_a_is_the_acceptable_floor() -> None:
    report = monitoring.evaluate_tls_report(
        "shop.example",
        {
            "status": "READY",
            "endpoints": [{"grade": "A+"}, {"grade": "A"}],
        },
    )

    assert report["ok"] is True
    assert report["grade"] == "A"
    assert report["status"] == "READY"


def test_tls_grade_below_a_fails_and_reports_the_worst_endpoint() -> None:
    report = monitoring.evaluate_tls_report(
        "shop.example",
        {
            "status": "READY",
            "endpoints": [{"grade": "A+"}, {"grade": "B"}],
        },
    )

    assert report["ok"] is False
    assert report["grade"] == "B"


def test_tls_not_ready_yet_is_a_failure_not_a_crash() -> None:
    report = monitoring.evaluate_tls_report(
        "shop.example", {"status": "IN_PROGRESS", "endpoints": []}
    )

    assert report["ok"] is False
    assert report["grade"] is None
    assert report["status"] == "IN_PROGRESS"


def test_tls_fetch_polls_until_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    payloads = [
        {"status": "DNS", "endpoints": []},
        {"status": "READY", "endpoints": [{"grade": "A"}]},
    ]

    def fake_fetch(_url: str, **_kwargs: Any) -> dict[str, Any]:
        return payloads.pop(0)

    monkeypatch.setattr(monitoring.time, "sleep", lambda _seconds: None)

    report = monitoring.fetch_tls_report(
        "shop.example", fetch_json=fake_fetch, attempts=5, delay=0
    )

    assert report["ok"] is True
    assert report["grade"] == "A"


def test_pdfjs_pin_review_reports_the_line_and_the_floor() -> None:
    report = monitoring.evaluate_pdfjs_pin(
        "^2.16.105",
        ["2.16.1", "2.16.105", "2.16.106", "3.11.174", "4.2.67"],
    )

    assert report["ok"] is True
    assert report["pin"] == "2.16.105"
    assert report["latest216"] == "2.16.106"
    assert report["latest"] == "4.2.67"
    assert report["pinIsLatest216"] is False
    assert report["majorUpgradeAvailable"] is True
    assert "NFR-15" in report["deviceFloor"]
    assert "reference-device" in report["recommendation"]


def test_pdfjs_pin_review_accepts_the_newest_216_line() -> None:
    report = monitoring.evaluate_pdfjs_pin(
        "2.16.106", ["2.16.105", "2.16.106", "3.0.0"]
    )

    assert report["pinIsLatest216"] is True
    assert report["latest216"] == "2.16.106"


def test_pdfjs_fetch_reads_the_registry() -> None:
    seen: list[str] = []

    def fake_fetch(url: str, **_kwargs: Any) -> dict[str, Any]:
        seen.append(url)
        return {"versions": {"2.16.105": {}, "3.1.1": {}}}

    report = monitoring.fetch_pdfjs_pin_review(
        "2.16.105", fetch_json=fake_fetch
    )

    assert "registry.npmjs.org/pdfjs-dist" in seen[0]
    assert report["pin"] == "2.16.105"
    assert report["latest"] == "3.1.1"


def test_lighthouse_urls_are_home_catalog_and_the_first_book_pages() -> None:
    sitemap = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url><loc>https://shop.example/about</loc></url>
      <url><loc>https://shop.example/books/alpha-2026</loc></url>
      <url><loc>https://shop.example/books/beta-2025</loc></url>
      <url><loc>https://shop.example/books/gamma-2024</loc></url>
      <url><loc>https://shop.example/books/delta-2023</loc></url>
    </urlset>
    """

    urls = monitoring.discover_lighthouse_urls(
        "https://shop.example/", top_books=3, fetch_text=lambda _url: sitemap
    )

    assert urls == [
        "https://shop.example/",
        "https://shop.example/catalog",
        "https://shop.example/books/alpha-2026",
        "https://shop.example/books/beta-2025",
        "https://shop.example/books/gamma-2024",
    ]


def test_lighthouse_urls_fall_back_to_home_and_catalog_without_a_sitemap() -> None:
    def broken(_url: str) -> str:
        raise OSError("sitemap unavailable")

    urls = monitoring.discover_lighthouse_urls(
        "https://shop.example", fetch_text=broken
    )

    assert urls == ["https://shop.example/", "https://shop.example/catalog"]


def test_run_lighthouse_stops_on_the_first_failure() -> None:
    calls: list[str] = []

    def fake_fetch(url: str, **_kwargs: Any) -> dict[str, Any]:
        calls.append(url)
        if "beta" in url:
            return _lighthouse_payload(score=0.4)
        return _lighthouse_payload()

    report = monitoring.run_lighthouse(
        ["https://shop.example/", "https://shop.example/books/beta", "https://shop.example/books/gamma"],
        fetch_json=fake_fetch,
    )

    assert report["ok"] is False
    assert len(report["pages"]) == 2
    assert "books%2Fbeta" in calls[-1]
    assert report["failedUrls"] == ["https://shop.example/books/beta"]


def test_reports_serialize_without_losing_arabic_free_ops_copy() -> None:
    report = monitoring.evaluate_lighthouse_report(
        "https://shop.example/", _lighthouse_payload()
    )

    encoded = json.dumps(report, ensure_ascii=False)
    assert '"ok": true' in encoded
