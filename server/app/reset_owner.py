"""Reset the owner's credentials from the server (Story 2.7 / SC-4).

The documented SSH fallback when email recovery is unavailable. Run through
``deploy/scripts/reset_owner.sh`` so the container and paths are correct:

    ./deploy/scripts/reset_owner.sh --name owner --disable-totp

Prompts twice for the new password unless ``--password`` is supplied (scripted
staging). It re-activates the account, clears lock/failure state, invalidates
any outstanding magic link, and (when asked) removes TOTP so the owner can sign
in with the password alone and re-enroll from the manager screen.
"""

from __future__ import annotations

import argparse
import getpass

from app.db import session_scope
from app.services import staff


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Reset the owner account credentials.")
    parser.add_argument("--name", default="owner", help="owner account name")
    parser.add_argument(
        "--password",
        help="new password (prompted twice when omitted; min 10 chars)",
    )
    parser.add_argument(
        "--disable-totp",
        action="store_true",
        help="remove the TOTP secret so the owner can sign in with password only",
    )
    parser.add_argument(
        "--email",
        help="set/repair the recovery mailbox on the owner account",
    )
    args = parser.parse_args(argv)

    password = args.password
    if password is None:
        password = getpass.getpass("New owner password: ")
        confirmation = getpass.getpass("Confirm password: ")
        if password != confirmation:
            print("كلمتا المرور غير متطابقتين. لم يتغيّر شيء.")
            return 1

    try:
        with session_scope() as session:
            account = staff.reset_owner_password(
                session,
                args.name,
                password,
                disable_totp=args.disable_totp,
            )
            if args.email:
                account.email = args.email.strip() or None
            session.flush()
            name = account.account_name
    except staff.StaffError as exc:
        print(exc.message_ar)
        print(exc.message_ar)
        return 1

    print(f"تمت إعادة تعيين بيانات حساب المالك: {name}")
    print(f"owner credentials reset: {name}")
    if args.disable_totp:
        print("أُوقف رمز Google Authenticator؛ سجّل الدخول بكلمة المرور ثم أعد التسجيل.")
        print("TOTP disabled; sign in with the password, then enroll a new authenticator.")
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
