"""Owner bootstrap for a fresh deployment (Story 2.1).

Run once, from the server directory:

    uv run python -m app.bootstrap_owner --name owner --enroll-totp \
        --qr-path owner-totp.png

The password is read interactively unless ``--password`` is supplied (useful
for scripted staging). The account gets an Argon2id hash and
``can_manage_users``; its TOTP secret is optional but recommended.
"""

from __future__ import annotations

import argparse
import base64
import getpass
from pathlib import Path

from app.db import session_scope
from app.services import staff


def _write_qr(data_url: str, path: Path) -> None:
    payload = data_url.split(",", 1)[1]
    path.write_bytes(base64.b64decode(payload))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create the owner account once.")
    parser.add_argument("--name", required=True, help="owner account name")
    parser.add_argument("--password", help="Argon2id password (prompted if omitted)")
    parser.add_argument(
        "--enroll-totp",
        action="store_true",
        help="also enroll TOTP (the owner then signs in with password + code)",
    )
    parser.add_argument(
        "--qr-path",
        type=Path,
        help="write the enrollment QR PNG here (only with --enroll-totp)",
    )
    parser.add_argument(
        "--email",
        help="owner's recovery mailbox (used by the magic-link recovery, Story 2.7)",
    )
    args = parser.parse_args(argv)

    password = args.password or getpass.getpass("Owner password: ")
    if args.password is None:
        confirmation = getpass.getpass("Confirm password: ")
        if password != confirmation:
            print("كلمتا المرور غير متطابقتين. لم يُنشأ الحساب.")
            return 1

    try:
        with session_scope() as session:
            account, secret, qr = staff.create_owner(
                session,
                args.name,
                password,
                enroll_totp=args.enroll_totp,
                email=args.email,
            )
            account_name = account.account_name
    except staff.StaffError as exc:
        print(exc.message_ar)
        return 1

    print(f"owner created: {account_name}")
    if secret and qr:
        if args.qr_path:
            _write_qr(qr, args.qr_path)
            print(f"enrollment QR written to {args.qr_path}")
        print(f"TOTP secret: {secret}")
        print(f"Provisioning URI: {staff.provisioning_uri(account_name, secret)}")
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
