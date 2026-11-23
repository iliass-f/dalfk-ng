"""Daily backups, weekly verification and one-command restore (Story 4.3).

The shop runs on one SQLite database and one media volume. That is a choice,
not a gamble — but only if the copy is honest:

* **The database travels through SQLite's online backup API.** A raw ``cp`` of
  a live WAL database silently loses committed pages that still sit in the
  ``-wal`` file. ``sqlite3.Connection.backup`` sees every committed page, so
  the archive is a consistent snapshot even while staff are publishing.
* **The media library travels with it.** One archive carries the database, the
  media tree and a manifest of record counts, so a restore cannot half-happen.
* **Verification is a restore, not a checksum.** The weekly run extracts the
  latest archive, reconciles the manifest against the restored database and
  opens five random summary PDFs with pikepdf. A backup nobody has restored is
  a hope, not a backup.
* **Failures are recorded, never raised into cron's void.** The status file in
  ``backup_root`` feeds the owner's admin screen and the Grafana
  ``dalfk_backup_last_success_timestamp_seconds`` gauge.

The host cron entry (``deploy/scripts/backup.sh``) runs the CLI
(``python -m app.backup``) inside the app container, beside the database it
protects. ``restore.sh`` is the owner's one command.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import random
import shutil
import sqlite3
import tarfile
import tempfile
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath
from typing import Any
from zoneinfo import ZoneInfo

import pikepdf

from app.config import Settings

# Names inside the archive. Tests and the restore path address them directly.
DB_MEMBER = "dalfk.db"
MANIFEST_NAME = "manifest.json"
MEDIA_MEMBER = "media"

STATUS_NAME = "status.json"
ARCHIVE_GLOB = "backup-*.tar.gz"
MANIFEST_VERSION = 1

# The record-count contract reconciliation uses. Deliberately the catalog's
# durable nouns — not append-only history, whose growth is not a restore
# question. ``book_authors`` catches a half-restored M2M table.
COUNTED_TABLES: tuple[str, ...] = (
    "books",
    "editions",
    "authors",
    "book_authors",
    "categories",
)

# Plain-language failures. Staff never see a code, a trace, or «حدث خطأ».
_MESSAGES = {
    "no_backup": "لا توجد نسخة احتياطية للتحقق منها بعد.",
    "no_archive": "لا توجد نسخة احتياطية لاستعادتها.",
    "corrupt": "تعذّر قراءة النسخة الاحتياطية. الملف تالف أو غير مكتمل.",
    "count_mismatch": "لا تطابق الأعداد المسجّلة في النسخة مع قاعدتها. لا تعتمد عليها.",
    "unreadable_pdf": "تعذّر فتح بعض ملفات الملخّص داخل النسخة. النسخة غير مكتملة.",
    "confirmation_required": "استعادة النسخة تستبدل البيانات الحالية. أعد الأمر مع تأكيد صريح.",
    "archive_unsafe": "تحتوي النسخة على مسارات غير آمنة، فرُفضت الاستعادة.",
    "not_sqlite": "قاعدة البيانات ليست ملف SQLite؛ لا يمكن أخذ نسخة أونلاين منها.",
    "backup_failed": "تعذّر إنشاء النسخة الاحتياطية. تحقّق من مساحة القرص ثم أعد المحاولة.",
}


class BackupError(Exception):
    """A refusal the owner can read: stable code + Arabic sentence."""

    def __init__(self, code: str, message_ar: str) -> None:
        super().__init__(message_ar)
        self.code = code
        self.message_ar = message_ar


def _message(code: str, fallback: str | None = None) -> str:
    return _MESSAGES.get(code) or fallback or _MESSAGES["backup_failed"]


def _now(now: datetime | None = None) -> datetime:
    moment = now or datetime.now(UTC)
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def sqlite_path(settings: Settings) -> Path:
    """The on-disk database path behind ``DALFK_DATABASE_URL``.

    Only file-backed SQLite can be backed up; an in-memory or non-SQLite URL
    is a configuration mistake, reported in plain Arabic rather than a
    traceback in cron mail.
    """
    url = str(settings.database_url)
    prefix = "sqlite:///"
    if not url.startswith(prefix) or url in {"sqlite://", "sqlite:///"}:
        raise BackupError("not_sqlite", _message("not_sqlite"))
    path = Path(url[len(prefix) :])
    if not path.is_absolute():
        path = Path.cwd() / path
    return path


def table_counts(db_path: Path) -> dict[str, int]:
    """Row counts for the catalog's durable nouns (empty when unavailable)."""
    if not db_path.exists():
        return {}
    counts: dict[str, int] = {}
    with sqlite3.connect(db_path) as connection:
        for table in COUNTED_TABLES:
            exists = connection.execute(
                "select 1 from sqlite_master where type='table' and name=?",
                (table,),
            ).fetchone()
            if not exists:
                continue
            counts[table] = int(
                connection.execute(f'select count(*) from "{table}"').fetchone()[0]
            )
    return counts


def _media_files(media_root: Path) -> list[Path]:
    if not media_root.is_dir():
        return []
    return sorted(path for path in media_root.rglob("*") if path.is_file())


def _online_copy(source: Path, destination: Path) -> None:
    """Copy a live SQLite database through its online-backup API.

    ``backup()`` pages committed data out of the database (including pages
    still in the WAL); it is the only correct way to snapshot a live SQLite
    file. A raw file copy is explicitly forbidden (Story 4.3 AC).
    """
    if not source.exists():
        raise BackupError("backup_failed", _message("backup_failed"))
    destination.parent.mkdir(parents=True, exist_ok=True)
    with (
        sqlite3.connect(f"file:{source}?mode=ro", uri=True) as src,
        sqlite3.connect(destination) as dst,
    ):
        src.backup(dst)


def _status_path(settings: Settings) -> Path:
    return settings.backup_root / STATUS_NAME


def _read_status(settings: Settings) -> dict[str, Any]:
    path = _status_path(settings)
    try:
        payload = json.loads(path.read_text("utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _write_status(settings: Settings, status: dict[str, Any]) -> None:
    """Atomically replace the status file so a reader never sees half JSON."""
    path = _status_path(settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(status, ensure_ascii=False, indent=2, sort_keys=True)
    descriptor, temporary = tempfile.mkstemp(
        prefix=".status-", suffix=".json", dir=path.parent
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def _record(
    settings: Settings,
    key: str,
    value: dict[str, Any],
    *,
    clear: Iterable[str] = (),
) -> None:
    status = _read_status(settings)
    status[key] = value
    for other in clear:
        status.pop(other, None)
    # A read-only status file must not turn a good backup into a failure.
    with contextlib.suppress(OSError):
        _write_status(settings, status)


def _archives(settings: Settings) -> list[Path]:
    if not settings.backup_root.is_dir():
        return []
    return sorted(settings.backup_root.glob(ARCHIVE_GLOB))


def _rotate_local(settings: Settings) -> None:
    keep = max(1, int(settings.backup_local_retention_days))
    archives = _archives(settings)
    for stale in archives[:-keep] if len(archives) > keep else []:
        stale.unlink(missing_ok=True)


def run_backup(
    settings: Settings, *, now: datetime | None = None
) -> dict[str, Any]:
    """Create one consistent archive, rotate locally, record the outcome."""
    moment = _now(now)
    partial: Path | None = None
    try:
        settings.backup_root.mkdir(parents=True, exist_ok=True)
        live = sqlite_path(settings)
        media_files = _media_files(settings.media_root)

        artifact = settings.backup_root / (
            f"backup-{moment.astimezone(UTC):%Y%m%dT%H%M%SZ}.tar.gz"
        )
        partial = artifact.with_name(f".{artifact.name}.partial")
        partial.unlink(missing_ok=True)

        with tempfile.TemporaryDirectory(
            prefix="dalfk-backup-", dir=settings.backup_root
        ) as staging:
            staged_db = Path(staging) / DB_MEMBER
            _online_copy(live, staged_db)
            # Counts come from the snapshot, not the live file: a publish that
            # lands between the copy and the count must not make the manifest
            # disagree with its own archive.
            counts = table_counts(staged_db)
            manifest = {
                "version": MANIFEST_VERSION,
                "createdAt": moment.isoformat(),
                "counts": counts,
                "mediaFileCount": len(media_files),
            }
            with tarfile.open(partial, "w:gz") as tar:
                tar.add(staged_db, arcname=DB_MEMBER)
                if settings.media_root.is_dir():
                    tar.add(settings.media_root, arcname=MEDIA_MEMBER)
                data = json.dumps(manifest, ensure_ascii=False).encode("utf-8")
                info = tarfile.TarInfo(MANIFEST_NAME)
                info.size = len(data)
                info.mtime = int(moment.timestamp())
                tar.addfile(info, io.BytesIO(data))
        os.replace(partial, artifact)

        _rotate_local(settings)
        size = artifact.stat().st_size
        _record(
            settings,
            "lastBackup",
            {
                "at": moment.astimezone(UTC).isoformat(),
                "ok": True,
                "artifact": artifact.name,
                "sizeBytes": size,
                "counts": counts,
                "mediaFileCount": len(media_files),
            },
            clear=("lastFailure",),
        )
        return {
            "ok": True,
            "artifact": str(artifact),
            "sizeBytes": size,
            "counts": counts,
            "mediaFileCount": len(media_files),
        }
    except Exception as exc:  # noqa: BLE001 - recorded, never raised into cron
        message = (
            exc.message_ar
            if isinstance(exc, BackupError)
            else _message("backup_failed")
        )
        code = exc.code if isinstance(exc, BackupError) else "backup_failed"
        if partial is not None:
            with contextlib.suppress(OSError):
                partial.unlink(missing_ok=True)
        failure = {
            "at": moment.astimezone(UTC).isoformat(),
            "code": code,
            "messageAr": message,
        }
        try:
            status = _read_status(settings)
            status["lastFailure"] = failure
            if status.get("lastBackup", {}).get("ok") is False:
                status.pop("lastBackup", None)
            _write_status(settings, status)
        except OSError:
            pass
        return {"ok": False, "code": code, "messageAr": message}


def read_manifest(archive: Path) -> dict[str, Any]:
    """Read the manifest without unpacking the media tree."""
    with tarfile.open(archive, "r:gz") as tar:
        member = tar.getmember(MANIFEST_NAME)
        handle = tar.extractfile(member)
        if handle is None:
            raise BackupError("corrupt", _message("corrupt"))
        return json.loads(handle.read().decode("utf-8"))


def _safe_members(tar: tarfile.TarFile) -> None:
    for member in tar.getmembers():
        path = PurePosixPath(member.name)
        if path.is_absolute() or ".." in path.parts:
            raise BackupError("archive_unsafe", _message("archive_unsafe"))


def _extract(archive: Path, destination: Path) -> None:
    with tarfile.open(archive, "r:gz") as tar:
        _safe_members(tar)
        tar.extractall(destination, filter="data")


def _latest_archive(settings: Settings) -> Path | None:
    archives = _archives(settings)
    return archives[-1] if archives else None


def _summaries(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    # The ingest pipeline names summary scans ``summary.<hash>.pdf``; other PDFs
    # in the media volume are not the artifact NFR-7 asks us to open.
    return sorted(
        path
        for path in root.rglob("summary.*.pdf")
        if path.is_file()
    )


def verify_latest_backup(
    settings: Settings, *, now: datetime | None = None
) -> dict[str, Any]:
    """Restore the latest archive to a scratch dir and prove it is usable.

    Reconciliation is exact: the manifest's counts must match the restored
    database, and five random summary PDFs must open. The result is recorded
    for the owner's screen whether it passes or fails.
    """
    moment = _now(now)
    archive = _latest_archive(settings)
    if archive is None:
        report = {
            "ok": False,
            "messageAr": _message("no_backup"),
            "sampleSize": 0,
            "readable": 0,
            "artifact": None,
        }
        _record(
            settings,
            "lastRestoreTest",
            {
                "at": moment.astimezone(UTC).isoformat(),
                "ok": False,
                "counts": {},
                "sampleSize": 0,
                "readable": 0,
                "artifact": None,
                "messageAr": report["messageAr"],
            },
        )
        return report

    try:
        with tempfile.TemporaryDirectory(prefix="dalfk-restore-test-") as scratch:
            destination = Path(scratch)
            _extract(archive, destination)
            restored_db = destination / DB_MEMBER
            if not restored_db.exists():
                raise BackupError("corrupt", _message("corrupt"))
            manifest = read_manifest(archive)
            expected = dict(manifest.get("counts") or {})
            actual = table_counts(restored_db)

            if expected != actual:
                report = {
                    "ok": False,
                    "messageAr": _message("count_mismatch"),
                    "counts": actual,
                    "expectedCounts": expected,
                    "sampleSize": 0,
                    "readable": 0,
                    "artifact": archive.name,
                }
            else:
                summaries = _summaries(destination / MEDIA_MEMBER)
                sample_size = min(
                    max(0, int(settings.backup_restore_sample_size)),
                    len(summaries),
                )
                sample = random.sample(summaries, sample_size) if sample_size else []
                readable = 0
                for path in sample:
                    try:
                        with pikepdf.open(path) as pdf:
                            if len(pdf.pages) > 0:
                                readable += 1
                    except Exception:  # noqa: BLE001 - unreadable is the result
                        continue
                ok = readable == sample_size
                report = {
                    "ok": ok,
                    "counts": actual,
                    "sampleSize": sample_size,
                    "readable": readable,
                    "artifact": archive.name,
                    "messageAr": None if ok else _message("unreadable_pdf"),
                }
    except BackupError as exc:
        report = {
            "ok": False,
            "messageAr": exc.message_ar,
            "sampleSize": 0,
            "readable": 0,
            "artifact": archive.name,
        }
    except Exception:  # noqa: BLE001 - corrupt archives are an honest result
        report = {
            "ok": False,
            "messageAr": _message("corrupt"),
            "sampleSize": 0,
            "readable": 0,
            "artifact": archive.name,
        }

    _record(
        settings,
        "lastRestoreTest",
        {
            "at": moment.astimezone(UTC).isoformat(),
            "ok": bool(report["ok"]),
            "counts": report.get("counts", {}),
            "sampleSize": report.get("sampleSize", 0),
            "readable": report.get("readable", 0),
            "artifact": report.get("artifact"),
            "messageAr": report.get("messageAr"),
        },
    )
    return report


def restore_archive(
    settings: Settings, archive: Path, *, confirmed: bool = False
) -> dict[str, Any]:
    """Replace the live database and media volume with one archive.

    This is the disaster path, so it refuses without an explicit confirmation
    and refuses archives carrying absolute or ``..`` members. The database is
    swapped atomically (stale WAL/SHM siblings removed first); media is
    replaced as a tree.
    """
    if not confirmed:
        raise BackupError("confirmation_required", _message("confirmation_required"))
    archive = Path(archive)
    if not archive.exists():
        raise BackupError("no_archive", _message("no_archive"))

    with tempfile.TemporaryDirectory(prefix="dalfk-restore-") as scratch:
        destination = Path(scratch)
        try:
            _extract(archive, destination)
        except BackupError:
            raise
        except Exception as exc:  # noqa: BLE001 - a corrupt archive is a refusal
            raise BackupError("corrupt", _message("corrupt")) from exc

        restored_db = destination / DB_MEMBER
        if not restored_db.exists():
            raise BackupError("corrupt", _message("corrupt"))

        live = sqlite_path(settings)
        live.parent.mkdir(parents=True, exist_ok=True)
        for suffix in ("", "-wal", "-shm"):
            Path(f"{live}{suffix}").unlink(missing_ok=True)
        # Stage next to the target so the swap is atomic within one filesystem
        # (the scratch dir may live on another mount).
        staged_live = live.with_name(f".{live.name}.restore")
        staged_live.unlink(missing_ok=True)
        shutil.copy2(restored_db, staged_live)
        os.replace(staged_live, live)

        restored_media = destination / MEDIA_MEMBER
        if restored_media.is_dir():
            if settings.media_root.exists():
                shutil.rmtree(settings.media_root)
            settings.media_root.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(restored_media), str(settings.media_root))

        counts = table_counts(live)
        _record(
            settings,
            "lastRestore",
            {
                "at": _now().astimezone(UTC).isoformat(),
                "ok": True,
                "artifact": archive.name,
                "counts": counts,
            },
        )
        return {
            "ok": True,
            "artifact": archive.name,
            "counts": counts,
            "mediaFileCount": len(_media_files(settings.media_root)),
        }


def record_offsite_sync(
    settings: Settings,
    *,
    ok: bool,
    message_ar: str | None = None,
    now: datetime | None = None,
) -> None:
    """Record the rclone leg for the owner's screen (cron can fail too)."""
    _record(
        settings,
        "lastOffsiteSync",
        {
            "at": _now(now).astimezone(UTC).isoformat(),
            "ok": bool(ok),
            "messageAr": message_ar
            or (
                None
                if ok
                else "تعذّر رفع النسخة إلى OneDrive. تحقّق من الاتصال ثم أعد المحاولة."
            ),
        },
    )


def next_scheduled_run(
    settings: Settings, *, now: datetime | None = None
) -> datetime:
    """The next daily run, in the shop's timezone (Africa/Casablanca)."""
    zone = ZoneInfo(settings.backup_timezone)
    local_now = _now(now).astimezone(zone)
    scheduled = local_now.replace(
        hour=int(settings.backup_schedule_hour),
        minute=int(settings.backup_schedule_minute),
        second=0,
        microsecond=0,
    )
    if scheduled <= local_now:
        scheduled += timedelta(days=1)
    return scheduled


def last_backup_success_timestamp(settings: Settings) -> float | None:
    """Epoch seconds of the last successful backup, for the Grafana gauge."""
    last = _read_status(settings).get("lastBackup")
    if not isinstance(last, dict) or not last.get("ok") or not last.get("at"):
        return None
    try:
        return datetime.fromisoformat(str(last["at"])).timestamp()
    except ValueError:
        return None


def status_report(settings: Settings) -> dict[str, Any]:
    """Everything the owner's screen shows — computed cheaply, no unpacking."""
    status = _read_status(settings)
    archives = _archives(settings)
    return {
        "generatedAt": datetime.now(UTC).isoformat(),
        "nextScheduledAt": next_scheduled_run(settings).astimezone(UTC).isoformat(),
        "backupCount": len(archives),
        "totalBytes": sum(path.stat().st_size for path in archives),
        "retention": {
            "localDays": int(settings.backup_local_retention_days),
            "offsiteDays": int(settings.backup_offsite_retention_days),
        },
        "lastBackup": status.get("lastBackup"),
        "lastRestoreTest": status.get("lastRestoreTest"),
        "lastOffsiteSync": status.get("lastOffsiteSync"),
        "lastFailure": status.get("lastFailure"),
    }
