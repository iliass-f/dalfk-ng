"""Production checks: Lighthouse, TLS grade and the pdf.js pin review (Story 4.4).

The standing cadences live on the host cron (``deploy/scripts/checks.sh``) and
call this module through ``python -m app.production_checks`` inside the app
container. Network access is isolated behind small fetch helpers so the budgets
and judgements are unit-tested against fixtures:

* **Lighthouse** — Google's PageSpeed Insights runs the same mobile Lighthouse
  the Story-1.11 gate uses. Performance ≥ 90, LCP ≤ 2.5 s and the ≤ 1 MB
  first-view transfer are blocking (NFR-1/2/3).
* **TLS** — SSL Labs' external grade must be A or A+ (NFR-9's post-renewal
  scan; Story 4.6 records the launch evidence).
* **pdf.js** — the 2.16.x legacy pin is re-evaluated monthly against the
  NFR-15 device floor. The tickler never bumps the pin silently: it reports
  and a human re-runs the reference-device pass.

Failures return a report with ``ok: false`` and the CLI exits non-zero so cron
mail and the report file both carry the result.
"""

from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

LIGHTHOUSE_MIN_SCORE = 90
LCP_BUDGET_MS = 2_500
TRANSFER_BUDGET_BYTES = 1_000_000
TLS_ACCEPTABLE_GRADES = frozenset({"A+", "A"})
TLS_GRADE_ORDER = ("A+", "A", "A-", "B", "C", "D", "E", "F", "T", "M")
PSI_ENDPOINT = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
SSL_LABS_ENDPOINT = "https://api.ssllabs.com/api/v3/analyze"
NPM_PDFJS_ENDPOINT = "https://registry.npmjs.org/pdfjs-dist"
DEVICE_FLOOR = "Chrome 71 / Safari 12.1 / iOS 12.2 (NFR-15)"
_UA = "dalfk-ng-production-checks/1.0"


class MonitoringError(Exception):
    """A check could not produce a verdict (malformed payload, network)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def fetch_json(url: str, *, timeout: float = 90.0) -> dict[str, Any]:
    request = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def fetch_text(url: str, *, timeout: float = 30.0) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
        return response.read().decode("utf-8")


# ── Weekly production Lighthouse (NFR-1) ─────────────────────────────────


def evaluate_lighthouse_report(
    url: str, payload: dict[str, Any]
) -> dict[str, Any]:
    """Apply the same mobile budgets as the Story-1.11 blocking gate."""
    if not isinstance(payload, dict):
        raise MonitoringError("invalid_report", "The Lighthouse response is not a JSON object.")
    result = payload.get("lighthouseResult") or {}
    categories = result.get("categories") or {}
    audits = result.get("audits") or {}
    score = (categories.get("performance") or {}).get("score")
    lcp = (audits.get("largest-contentful-paint") or {}).get("numericValue")
    transfer = (audits.get("total-byte-weight") or {}).get("numericValue")
    if score is None or lcp is None or transfer is None:
        raise MonitoringError(
            "invalid_report",
            "The Lighthouse response is missing its performance score, LCP or transfer size.",
        )

    performance = round(float(score) * 100)
    lcp_ms = round(float(lcp))
    transfer_bytes = int(float(transfer))
    failed: list[str] = []
    if performance < LIGHTHOUSE_MIN_SCORE:
        failed.append("performance")
    if lcp_ms > LCP_BUDGET_MS:
        failed.append("lcp")
    if transfer_bytes > TRANSFER_BUDGET_BYTES:
        failed.append("transfer")

    return {
        "url": url,
        "ok": not failed,
        "performance": performance,
        "lcpMs": lcp_ms,
        "transferBytes": transfer_bytes,
        "failed": failed,
        "budgets": {
            "performance": LIGHTHOUSE_MIN_SCORE,
            "lcpMs": LCP_BUDGET_MS,
            "transferBytes": TRANSFER_BUDGET_BYTES,
        },
    }


def fetch_lighthouse_report(
    url: str,
    *,
    api_key: str | None = None,
    fetch_json: Callable[..., dict[str, Any]] = fetch_json,
) -> dict[str, Any]:
    parameters = [
        ("url", url),
        ("strategy", "mobile"),
        ("category", "performance"),
        ("category", "accessibility"),
    ]
    if api_key:
        parameters.append(("key", api_key))
    endpoint = f"{PSI_ENDPOINT}?{urllib.parse.urlencode(parameters)}"
    return evaluate_lighthouse_report(url, fetch_json(endpoint))


def discover_lighthouse_urls(
    origin: str,
    *,
    top_books: int = 3,
    fetch_text: Callable[..., str] = fetch_text,
) -> list[str]:
    """Home, the catalog and the first N book pages from the sitemap.

    Page-view analytics arrive in later epics; until then the sitemap's first
    published books stand in for "top book pages" deterministically. A missing
    sitemap still leaves the two most important public surfaces checked.
    """
    base = origin.rstrip("/")
    urls = [f"{base}/", f"{base}/catalog"]
    try:
        sitemap = fetch_text(f"{base}/sitemap.xml")
    except Exception:  # noqa: BLE001 - a fallback, never a crash
        return urls

    for match in re.findall(r"<loc>\s*(.*?)\s*</loc>", sitemap):
        if "/books/" not in match:
            continue
        if match not in urls:
            urls.append(match)
        if len(urls) >= 2 + max(0, top_books):
            break
    return urls


def run_lighthouse(
    urls: list[str],
    *,
    api_key: str | None = None,
    fetch_json: Callable[..., dict[str, Any]] = fetch_json,
) -> dict[str, Any]:
    """Check each URL, stopping at the first failure (cron reports one run)."""
    pages: list[dict[str, Any]] = []
    failed_urls: list[str] = []
    for url in urls:
        try:
            page = fetch_lighthouse_report(url, api_key=api_key, fetch_json=fetch_json)
        except Exception as exc:  # noqa: BLE001 - a check failure is a result
            page = {"url": url, "ok": False, "error": str(exc), "failed": ["fetch"]}
        pages.append(page)
        if not page.get("ok"):
            failed_urls.append(url)
            break
    return {
        "ok": not failed_urls,
        "pages": pages,
        "failedUrls": failed_urls,
        "checked": len(pages),
    }


# ── TLS grade after Caddy's renewal (NFR-9) ──────────────────────────────


def _worst_grade(grades: list[str]) -> str:
    ranked = [grade for grade in grades if grade in TLS_GRADE_ORDER]
    if len(ranked) != len(grades):
        return "UNKNOWN"
    return max(ranked, key=TLS_GRADE_ORDER.index)


def evaluate_tls_report(host: str, payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise MonitoringError("invalid_report", "The TLS response is not a JSON object.")
    status = str(payload.get("status") or "")
    endpoints = payload.get("endpoints") or []
    grades = [
        str(endpoint.get("grade"))
        for endpoint in endpoints
        if isinstance(endpoint, dict) and endpoint.get("grade")
    ]
    grade = _worst_grade(grades) if grades else None
    ok = status == "READY" and grade in TLS_ACCEPTABLE_GRADES
    return {
        "host": host,
        "ok": ok,
        "status": status,
        "grade": grade,
        "endpoints": len(endpoints),
        "acceptable": sorted(TLS_ACCEPTABLE_GRADES),
    }


def fetch_tls_report(
    host: str,
    *,
    attempts: int = 20,
    delay: float = 15.0,
    fetch_json: Callable[..., dict[str, Any]] = fetch_json,
) -> dict[str, Any]:
    query = urllib.parse.urlencode({"host": host, "all": "done", "maxAge": 24})
    endpoint = f"{SSL_LABS_ENDPOINT}?{query}"
    payload: dict[str, Any] = {}
    for attempt in range(max(1, attempts)):
        payload = fetch_json(endpoint)
        if payload.get("status") not in {"DNS", "IN_PROGRESS"}:
            break
        if attempt < attempts - 1:
            time.sleep(delay)
    return evaluate_tls_report(host, payload)


# ── pdf.js 2.16.x pin review (NFR-15) ────────────────────────────────────

_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


def _version_key(version: str) -> tuple[int, int, int]:
    parts = version.split(".")
    return (int(parts[0]), int(parts[1]), int(parts[2]))


def evaluate_pdfjs_pin(pinned: str, versions: list[str]) -> dict[str, Any]:
    """Report the 2.16.x line and whether the pin still tracks it.

    The review is deliberately advisory (``ok: true``): the pin is a device
    decision, not a build failure. A human re-runs the NFR-15 reference-device
    pass before any bump — especially a major one.
    """
    clean = pinned.strip().lstrip("^~=v")
    if not _SEMVER_RE.fullmatch(clean):
        raise MonitoringError(
            "invalid_version", f"Not a semantic pdf.js version: {pinned!r}"
        )

    plain = [version for version in versions if _SEMVER_RE.fullmatch(version)]
    if not plain:
        raise MonitoringError(
            "invalid_registry", "The npm registry returned no usable versions."
        )
    line = [version for version in plain if version.startswith("2.16.")]
    latest_216 = max(line, key=_version_key) if line else None
    latest = max(plain, key=_version_key)
    pinned_major = _version_key(clean)[0]

    return {
        "ok": True,
        "pin": clean,
        "latest216": latest_216,
        "latest": latest,
        "pinIsLatest216": latest_216 == clean,
        "majorUpgradeAvailable": _version_key(latest)[0] > pinned_major,
        "deviceFloor": DEVICE_FLOOR,
        "recommendation": (
            "Keep the 2.16.x legacy pin while the NFR-15 floor holds. "
            "Before moving to a newer line, run the full reference-device pass "
            "(2016-era Android, modern Android, recent iPhone) and the pdf.js "
            "smoke suite; the viewer's last legacy-compatible line protects the "
            "iOS 12 / Safari 12.1 reference device."
        ),
        "reviewedAt": time.strftime("%Y-%m-%d", time.gmtime()),
    }


def fetch_pdfjs_pin_review(
    pinned: str,
    *,
    fetch_json: Callable[..., dict[str, Any]] = fetch_json,
) -> dict[str, Any]:
    payload = fetch_json(NPM_PDFJS_ENDPOINT)
    versions = list((payload.get("versions") or {}).keys())
    return evaluate_pdfjs_pin(pinned, versions)


def read_pinned_pdfjs(package_json: Path) -> str:
    payload = json.loads(package_json.read_text(encoding="utf-8"))
    try:
        return str(payload["dependencies"]["pdfjs-dist"])
    except KeyError as exc:
        raise MonitoringError(
            "invalid_package", f"pdfjs-dist is not a dependency in {package_json}"
        ) from exc
