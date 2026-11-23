"""Standing production checks CLI (Story 4.4).

The host cron wrapper ``deploy/scripts/checks.sh`` runs:

    python -m app.production_checks lighthouse
    python -m app.production_checks tls
    python -m app.production_checks pin-review --pin <version>

Each command prints one JSON report on stdout and exits non-zero when the
check fails, so cron mail and the report file both carry the verdict. The
pdf.js review is advisory (NFR-15's device pass is human) and always exits 0.
"""

from __future__ import annotations

import argparse
import json
import urllib.parse
from pathlib import Path

from app.config import get_settings
from app.services import monitoring


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.production_checks",
        description="Weekly Lighthouse, post-renewal TLS grade and pdf.js pin review.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    lighthouse = subparsers.add_parser(
        "lighthouse", help="run mobile Lighthouse over home/catalog/top books"
    )
    lighthouse.add_argument("--origin", default=None)
    lighthouse.add_argument(
        "--url",
        action="append",
        default=[],
        help="explicit URL (repeatable); defaults to home + catalog + top books",
    )
    lighthouse.add_argument("--top-books", type=int, default=3)

    tls = subparsers.add_parser("tls", help="fetch the external TLS grade")
    tls.add_argument("--host", default=None)

    pin = subparsers.add_parser(
        "pin-review", help="re-evaluate the pdf.js 2.16.x pin against NFR-15"
    )
    pin.add_argument("--pin", default=None)
    pin.add_argument(
        "--package-json",
        type=Path,
        default=None,
        help="read the pin from a package.json instead of --pin",
    )
    return parser


def _host_from_origin(origin: str) -> str:
    parsed = urllib.parse.urlsplit(origin)
    if not parsed.hostname:
        raise monitoring.MonitoringError(
            "invalid_origin", f"Cannot read a hostname from {origin!r}"
        )
    return parsed.hostname


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    settings = get_settings()

    try:
        if arguments.command == "lighthouse":
            origin = arguments.origin or settings.public_origin
            urls = arguments.url or monitoring.discover_lighthouse_urls(
                origin, top_books=arguments.top_books
            )
            report = monitoring.run_lighthouse(
                urls, api_key=_psi_key(settings)
            )
        elif arguments.command == "tls":
            host = arguments.host or _host_from_origin(settings.public_origin)
            report = monitoring.fetch_tls_report(host)
        elif arguments.command == "pin-review":
            pinned = arguments.pin
            if pinned is None and arguments.package_json is not None:
                pinned = monitoring.read_pinned_pdfjs(arguments.package_json)
            if pinned is None:
                raise monitoring.MonitoringError(
                    "missing_pin",
                    "Pass --pin or --package-json so the review names the pin.",
                )
            report = monitoring.fetch_pdfjs_pin_review(pinned)
        else:  # pragma: no cover - argparse rejects unknown commands
            return 2
    except monitoring.MonitoringError as exc:
        print(json.dumps({"ok": False, "code": exc.code, "message": exc.message}))
        return 1
    except Exception as exc:  # noqa: BLE001 - cron receives a readable result
        print(
            json.dumps(
                {
                    "ok": False,
                    "code": "check_failed",
                    "message": f"{type(exc).__name__}: {exc}",
                }
            )
        )
        return 1

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("ok") else 1


def _psi_key(settings) -> str | None:
    key = getattr(settings, "psi_api_key", None)
    if key is None:
        return None
    value = key.get_secret_value() if hasattr(key, "get_secret_value") else str(key)
    return value or None


if __name__ == "__main__":
    raise SystemExit(main())
