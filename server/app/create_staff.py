"""Create a named TOTP-only helper account (Story 2.1).

    uv run python -m app.create_staff --name chafika --qr-path chafika.png

Story 2.6 adds the manager-facing UI; this command exists for the initial
roster and local/staging setup. No password argument exists by design.
"""

from __future__ import annotations

import argparse
import base64
from pathlib import Path

from app.db import session_scope
from app.services import staff


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a staff account (TOTP only).")
    parser.add_argument("--name", required=True)
    parser.add_argument(
        "--manager",
        action="store_true",
        help="set can_manage_users (the boss/uncle flag)",
    )
    parser.add_argument(
        "--qr-path", type=Path, help="write the enrollment QR PNG here"
    )
    args = parser.parse_args(argv)

    try:
        with session_scope() as session:
            account, qr = staff.create_staff_account(
                session,
                args.name,
                can_manage_users=args.manager,
            )
            account_name = account.account_name
    except staff.StaffError as exc:
        print(exc.message_ar)
        return 1

    if args.qr_path:
        payload = qr.split(",", 1)[1]
        args.qr_path.write_bytes(base64.b64decode(payload))
        print(f"enrollment QR written to {args.qr_path}")
    print(f"staff account created: {account_name}")
    print(
        "Open the QR in Google Authenticator, then sign in with the account name "
        "and the current 6-digit code."
    )
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
