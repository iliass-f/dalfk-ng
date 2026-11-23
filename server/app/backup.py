"""Backup CLI (Story 4.3): ``python -m app.backup <command>``.

The host cron wrapper (``deploy/scripts/backup.sh``) calls these inside the app
container, where the SQLite file and media volume live. Output is plain lines
for cron mail; a failed command exits non-zero so the host notices, while the
status file keeps the Arabic sentence the owner's screen shows.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.config import get_settings
from app.services import backup


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.backup",
        description="Daily backups, weekly verification and one-command restore.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("run", help="create one daily archive and rotate locally")

    subparsers.add_parser(
        "verify", help="restore the latest archive to scratch and reconcile it"
    )

    subparsers.add_parser("status", help="print the owner's status report as JSON")

    restore = subparsers.add_parser("restore", help="replace the live data from an archive")
    restore.add_argument(
        "--archive",
        type=Path,
        default=None,
        help="archive path (defaults to the latest local archive)",
    )
    restore.add_argument(
        "--yes",
        action="store_true",
        help="confirm the destructive replace (required)",
    )

    offsite = subparsers.add_parser(
        "mark-offsite", help="record the result of the rclone OneDrive leg"
    )
    group = offsite.add_mutually_exclusive_group(required=True)
    group.add_argument("--ok", action="store_true")
    group.add_argument("--failed", action="store_true")
    offsite.add_argument("--message", default=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    settings = get_settings()

    if arguments.command == "run":
        result = backup.run_backup(settings)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result.get("ok") else 1

    if arguments.command == "verify":
        result = backup.verify_latest_backup(settings)
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result.get("ok") else 1

    if arguments.command == "status":
        print(json.dumps(backup.status_report(settings), ensure_ascii=False, indent=2))
        return 0

    if arguments.command == "restore":
        archive = arguments.archive or _latest(settings)
        if archive is None:
            print(backup._message("no_backup"), file=sys.stderr)
            return 1
        try:
            result = backup.restore_archive(
                settings, archive, confirmed=bool(arguments.yes)
            )
        except backup.BackupError as exc:
            print(exc.message_ar, file=sys.stderr)
            return 1
        print(json.dumps(result, ensure_ascii=False))
        return 0

    if arguments.command == "mark-offsite":
        backup.record_offsite_sync(
            settings,
            ok=bool(arguments.ok),
            message_ar=arguments.message,
        )
        print("recorded")
        return 0 if arguments.ok else 1

    return 2


def _latest(settings) -> Path | None:
    archives = sorted(settings.backup_root.glob(backup.ARCHIVE_GLOB))
    return archives[-1] if archives else None


if __name__ == "__main__":
    raise SystemExit(main())
