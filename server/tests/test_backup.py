"""Story 4.3 — daily backups, one-command restore and weekly verification.

The backup is an ops contract with one non-negotiable rule: SQLite is copied
through its **online backup API**, never by reading a live WAL file. These
tests drive the real service against a seeded file-backed database and prove:

* the archive captures committed WAL data a raw file copy would lose;
* the media library travels with the database and the manifest reconciles;
* local rotation honours the documented window;
* the weekly verification restores the latest archive, reconciles record
  counts and opens five random summary PDFs;
* failures are recorded honestly instead of raising into cron's void;
* restore is owner-runnable and refuses unsafe archive members.
"""

from __future__ import annotations

import io
import json
import sqlite3
import tarfile
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pikepdf
import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.seed import seed_catalog
from app.services import backup
from sqlalchemy.orm import sessionmaker

from media_helpers import summary_pdf_bytes


def _settings(tmp_path: Path, **updates: Any) -> Settings:
    return get_settings().model_copy(
        update={
            "environment": "test",
            "database_url": f"sqlite:///{tmp_path / 'live.db'}",
            "media_root": tmp_path / "media",
            "backup_root": tmp_path / "backups",
            "backup_timezone": "Africa/Casablanca",
            **updates,
        }
    )


def _seed(settings: Settings) -> dict[str, int]:
    engine = create_db_engine(settings.database_url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    session = factory()
    try:
        seed_catalog(session)
        session.commit()
    finally:
        session.close()
    engine.dispose()
    return backup.table_counts(backup.sqlite_path(settings))


def _write_summary(settings: Settings, book_id: int, index: int) -> Path:
    path = (
        settings.media_root
        / "books"
        / str(book_id)
        / f"summary.{index:016x}.pdf"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(summary_pdf_bytes(pages=2, title=f"Summary {index}"))
    return path


def _extract(archive: Path, destination: Path) -> Path:
    with tarfile.open(archive, "r:gz") as tar:
        tar.extractall(destination, filter="data")
    return destination


def _count_rows(db_path: Path, query: str) -> int:
    with sqlite3.connect(db_path) as connection:
        value = connection.execute(query).fetchone()[0]
    return int(value)


def _archive_with_manifest(
    path: Path,
    db_path: Path,
    manifest: dict[str, Any],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(path, "w:gz") as tar:
        tar.add(db_path, arcname=backup.DB_MEMBER)
        data = json.dumps(manifest).encode("utf-8")
        info = tarfile.TarInfo(backup.MANIFEST_NAME)
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))


def test_daily_backup_uses_sqlite_online_backup_not_a_raw_wal_copy(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    _seed(settings)

    # A committed row that is still only in the WAL: a raw `cp` of the live
    # .db file (the forbidden approach) would lose it. The online backup API
    # must see it.
    live = backup.sqlite_path(settings)
    raw = sqlite3.connect(live)
    try:
        raw.execute("PRAGMA wal_autocheckpoint=0")
        raw.execute(
            "INSERT INTO categories "
            "(slug, name_ar, name_fr, sort_order, created_at, updated_at) "
            "VALUES ('wal-marker', 'وسم', NULL, 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        )
        raw.commit()
        assert Path(f"{live}-wal").stat().st_size > 0

        summary = backup.run_backup(settings)
    finally:
        raw.close()

    assert summary["ok"] is True
    archive = Path(summary["artifact"])
    assert archive.exists()

    restored = _extract(archive, tmp_path / "restored")
    assert _count_rows(restored / backup.DB_MEMBER, "select count(*) from categories where slug='wal-marker'") == 1


def test_backup_archive_carries_media_and_a_reconciling_manifest(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    counts = _seed(settings)
    _write_summary(settings, 1, 1)

    summary = backup.run_backup(settings)
    archive = Path(summary["artifact"])

    with tarfile.open(archive, "r:gz") as tar:
        names = tar.getnames()
    assert backup.MANIFEST_NAME in names
    assert backup.DB_MEMBER in names
    assert any(name.startswith("media/books/1/summary.") for name in names)

    restored = _extract(archive, tmp_path / "restored")
    manifest = json.loads((restored / backup.MANIFEST_NAME).read_text("utf-8"))
    assert manifest["counts"] == counts
    assert manifest["mediaFileCount"] == 1
    assert backup.table_counts(restored / backup.DB_MEMBER) == counts


def test_local_rotation_keeps_the_documented_window(tmp_path: Path) -> None:
    settings = _settings(tmp_path, backup_local_retention_days=7)
    _seed(settings)
    start = datetime(2026, 1, 1, 3, 0, tzinfo=UTC)

    archives = [
        Path(backup.run_backup(settings, now=start + timedelta(days=offset))["artifact"])
        for offset in range(9)
    ]

    remaining = sorted(settings.backup_root.glob("backup-*.tar.gz"))
    assert len(remaining) == 7
    assert archives[0] not in remaining
    assert archives[1] not in remaining
    assert archives[-1] in remaining


def test_weekly_restore_verification_reconciles_counts_and_opens_five_pdfs(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    counts = _seed(settings)
    for index in range(6):
        _write_summary(settings, 1, index)
    archive = Path(backup.run_backup(settings)["artifact"])

    report = backup.verify_latest_backup(settings)

    assert report["ok"] is True
    assert report["counts"] == counts
    assert report["sampleSize"] == 5
    assert report["readable"] == 5
    assert report["artifact"] == archive.name

    status = backup.status_report(settings)
    assert status["lastRestoreTest"]["ok"] is True
    assert status["lastRestoreTest"]["readable"] == 5
    assert status["lastRestoreTest"]["at"]


def test_restore_verification_reports_an_honest_failure_when_no_backup_exists(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    _seed(settings)

    report = backup.verify_latest_backup(settings)

    assert report["ok"] is False
    assert "لا توجد نسخة" in report["messageAr"]
    assert backup.status_report(settings)["lastRestoreTest"]["ok"] is False


def test_restore_verification_rejects_a_corrupt_latest_archive_without_raising(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    _seed(settings)
    settings.backup_root.mkdir(parents=True, exist_ok=True)
    (settings.backup_root / "backup-20300101T000000Z.tar.gz").write_bytes(b"not a tar")

    report = backup.verify_latest_backup(settings)

    assert report["ok"] is False
    assert report["messageAr"]
    assert backup.status_report(settings)["lastRestoreTest"]["ok"] is False


def test_restore_verification_detects_a_manifest_count_mismatch(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    counts = _seed(settings)
    live = backup.sqlite_path(settings)
    wrong = dict(counts, books=counts["books"] + 1)
    _archive_with_manifest(
        settings.backup_root / "backup-20300101T000000Z.tar.gz",
        live,
        {
            "version": 1,
            "createdAt": "2030-01-01T00:00:00+00:00",
            "counts": wrong,
            "mediaFileCount": 0,
        },
    )

    report = backup.verify_latest_backup(settings)

    assert report["ok"] is False
    assert "الأعداد" in report["messageAr"]


def test_restore_archive_replaces_the_database_and_media_after_confirmation(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    counts = _seed(settings)
    media_file = _write_summary(settings, 1, 1)
    archive = Path(backup.run_backup(settings)["artifact"])

    live = backup.sqlite_path(settings)
    for suffix in ("", "-wal", "-shm"):
        Path(f"{live}{suffix}").unlink(missing_ok=True)
    media_file.unlink()
    assert not live.exists()

    with pytest.raises(backup.BackupError) as refusal:
        backup.restore_archive(settings, archive)
    assert refusal.value.code == "confirmation_required"
    assert "تأكيد" in refusal.value.message_ar

    result = backup.restore_archive(settings, archive, confirmed=True)

    assert result["counts"] == counts
    assert backup.table_counts(live) == counts
    assert media_file.exists()


def test_restore_archive_refuses_path_traversal_members(tmp_path: Path) -> None:
    settings = _settings(tmp_path)
    _seed(settings)
    archive = settings.backup_root / "backup-20300101T000000Z.tar.gz"
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "w:gz") as tar:
        info = tarfile.TarInfo("../evil.txt")
        payload = b"escape"
        info.size = len(payload)
        tar.addfile(info, io.BytesIO(payload))

    with pytest.raises(backup.BackupError) as excinfo:
        backup.restore_archive(settings, archive, confirmed=True)

    assert excinfo.value.code == "archive_unsafe"
    assert not (tmp_path / "evil.txt").exists()


def test_status_report_carries_next_run_retention_and_the_last_results(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    _seed(settings)
    before = backup.status_report(settings)

    assert before["lastBackup"] is None
    assert before["backupCount"] == 0
    assert before["retention"] == {"localDays": 7, "offsiteDays": 30}
    next_run = datetime.fromisoformat(before["nextScheduledAt"])
    assert next_run.tzinfo is not None
    assert next_run > datetime.now(UTC) - timedelta(minutes=1)

    backup.run_backup(settings)
    after = backup.status_report(settings)

    assert after["lastBackup"]["ok"] is True
    assert after["lastBackup"]["artifact"].endswith(".tar.gz")
    assert after["backupCount"] == 1
    assert after["totalBytes"] > 0
    assert after["lastFailure"] is None


def test_next_run_honours_the_shop_timezone(tmp_path: Path) -> None:
    settings = _settings(
        tmp_path, backup_schedule_hour=2, backup_schedule_minute=30
    )
    now = datetime(2026, 11, 23, 1, 0, tzinfo=UTC)  # 02:00 in Casablanca

    run = backup.next_scheduled_run(settings, now=now)

    assert run.astimezone(ZoneInfo("Africa/Casablanca")).hour == 2
    assert run.astimezone(ZoneInfo("Africa/Casablanca")).minute == 30
    assert run > now


def test_last_backup_success_timestamp_feeds_the_grafana_alert(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    _seed(settings)
    assert backup.last_backup_success_timestamp(settings) is None

    at = datetime(2026, 11, 23, 3, 0, tzinfo=UTC)
    backup.run_backup(settings, now=at)

    timestamp = backup.last_backup_success_timestamp(settings)
    assert timestamp == pytest.approx(at.timestamp())


def test_offsite_sync_result_is_recorded_for_the_owner_screen(
    tmp_path: Path,
) -> None:
    settings = _settings(tmp_path)
    _seed(settings)

    backup.record_offsite_sync(settings, ok=True)
    status = backup.status_report(settings)
    assert status["lastOffsiteSync"]["ok"] is True

    backup.record_offsite_sync(
        settings,
        ok=False,
        message_ar="تعذّر رفع النسخة إلى OneDrive. تحقّق من الاتصال.",
    )
    status = backup.status_report(settings)
    assert status["lastOffsiteSync"]["ok"] is False
    assert "OneDrive" in status["lastOffsiteSync"]["messageAr"]


def test_manifest_alone_can_be_read_from_an_archive(tmp_path: Path) -> None:
    """The status screen lists cheaply from the manifest, not by unpacking."""
    settings = _settings(tmp_path)
    _seed(settings)
    archive = Path(backup.run_backup(settings)["artifact"])

    manifest = backup.read_manifest(archive)

    assert manifest["version"] == 1
    assert manifest["counts"]["books"] > 0


def test_pikepdf_is_used_to_prove_summary_readability(tmp_path: Path) -> None:
    """Guard: verification opens the PDF, not just checks the filename."""
    settings = _settings(tmp_path)
    _seed(settings)
    path = _write_summary(settings, 1, 1)
    path.write_bytes(b"%PDF-1.4 broken")

    backup.run_backup(settings)
    report = backup.verify_latest_backup(settings)

    assert report["ok"] is False
    assert report["readable"] < report["sampleSize"]

    # A real PDF passes the same check.
    path.write_bytes(summary_pdf_bytes())
    backup.run_backup(settings)
    assert backup.verify_latest_backup(settings)["ok"] is True
    with pikepdf.open(io.BytesIO(path.read_bytes())) as pdf:
        assert len(pdf.pages) > 0
