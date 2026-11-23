"""Freeze/unfreeze the admin for the cutover runbook (Story 3.4).

    python -m app.admin_freeze on --reason "cutover 2026-11-23"
    python -m app.admin_freeze status
    python -m app.admin_freeze off
"""

from __future__ import annotations

import argparse
import json
import sys

from app.config import get_settings
from app.services import freeze


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Admin freeze sentinel for cutover.")
    parser.add_argument("action", choices=["on", "off", "status"])
    parser.add_argument("--reason", default="cutover")
    args = parser.parse_args(argv)

    settings = get_settings()
    if args.action == "on":
        payload = freeze.freeze(settings, reason=args.reason)
    elif args.action == "off":
        payload = freeze.unfreeze(settings)
    else:
        payload = freeze.status(settings)

    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
