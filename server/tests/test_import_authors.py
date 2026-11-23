"""Story 1.14 — the author importer maps portraits and sanitized bios.

Scope verified against the real dump: 989 authors, 70 referenced photos (all
present in ``legacy_backup/media``) and 493 non-empty bios. The importer is
dry-run first, reports every missing/unsafe photo, updates bios through the
sanitizer, and sends every portrait through the one media pipeline.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from app.models.catalog import Author
from app.services import catalog
from migration.import_authors import run_author_import
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from media_helpers import cover_image_bytes, media_settings

ROOT = Path(__file__).resolve().parents[2]
LEGACY_DUMP = ROOT / "legacy_backup" / "daralafak_2026_11_22_21_35_27.sql"
LEGACY_MEDIA = ROOT / "legacy_backup" / "media"
requires_legacy_dump = pytest.mark.skipif(
    not LEGACY_DUMP.exists() or not LEGACY_MEDIA.exists(),
    reason="real legacy dump/media not present in this checkout (skipped on CI)",
)

AUTHORS = """COPY public.authors_author (id, name, photo, description) FROM stdin;
10\tعبد الله المرابط\tphotos/a.jpg\t<p>سيرة <strong>موثقة</strong></p><script>alert(1)</script>
11\tJean-Luc Martin\t\\N\t
12\tمؤلف بلا صورة\tphotos/missing.jpg\tسيرة قصيرة
\\.
"""


def _fixtures(tmp_path: Path) -> tuple[Path, Path]:
    dump = tmp_path / "authors.sql"
    dump.write_text(AUTHORS, encoding="utf-8")
    media = tmp_path / "legacy-media"
    (media / "photos").mkdir(parents=True)
    (media / "photos" / "a.jpg").write_bytes(cover_image_bytes(1200, 1600))
    return dump, media


def _author(session: Session, slug: str) -> Author:
    author = session.scalar(select(Author).where(Author.slug == slug))
    assert author is not None
    return author


def test_dry_run_reports_photos_bios_and_missing_files_without_writing(
    tmp_path: Path, db_session: Session
) -> None:
    dump, media = _fixtures(tmp_path)

    report = run_author_import(dump, media, dry_run=True)

    assert report.source_counts == {
        "authors": 3,
        "photos": 2,
        "photoFilesPresent": 1,
        "photoFilesMissing": 1,
        "bios": 2,
        "emptyBios": 1,
    }
    assert report.planned["photos"] == 1
    assert report.planned["bios"] == 2
    assert len(report.skipped) == 1
    assert report.skipped[0].legacy_id == 12
    assert "missing" in report.skipped[0].reason
    assert report.reconciliation["photos"]["ok"] is True
    assert report.reconciliation["bios"]["ok"] is True
    assert report.reconciliation["emptyBios"]["ok"] is True

    assert int(db_session.scalar(select(func.count(Author.id))) or 0) == 0


def test_apply_maps_sanitized_bios_and_ingests_present_photos(
    tmp_path: Path, db_session: Session
) -> None:
    dump, media = _fixtures(tmp_path)
    settings = media_settings(tmp_path)

    report = run_author_import(
        dump,
        media,
        session=db_session,
        settings=settings,
        dry_run=False,
        run_audit=True,
    )

    assert report.migrated["photos"] == 1
    assert report.skipped_count == 1
    assert report.reconciliation["photos"] == {
        "source": 2,
        "migrated": 1,
        "alreadyPresent": 0,
        "skipped": 1,
        "ok": True,
    }
    assert report.reconciliation["bios"]["source"] == 2
    assert report.reconciliation["bios"]["stored"] == 2
    assert report.reconciliation["bios"]["ok"] is True
    assert report.reconciliation["emptyBios"] == {
        "source": 1,
        "storedEmpty": 1,
        "ok": True,
    }
    assert report.audit is not None
    assert report.audit["missing"] == 0

    first = _author(db_session, "legacy-author-10")
    assert first.photo_path is not None
    assert first.photo_path.startswith("/media/authors/")
    assert first.bio is not None
    assert first.bio.startswith("<p>")
    assert "<strong>موثقة</strong>" in first.bio
    assert "<script>" not in first.bio
    assert "alert" not in first.bio

    empty = _author(db_session, "legacy-author-11-jean-luc-martin")
    assert empty.bio is None
    assert empty.photo_path is None

    missing = _author(db_session, "legacy-author-12")
    assert missing.photo_path is None
    assert missing.bio == "<p>سيرة قصيرة</p>"


def test_rerun_is_idempotent(tmp_path: Path, db_session: Session) -> None:
    dump, media = _fixtures(tmp_path)
    settings = media_settings(tmp_path)
    run_author_import(
        dump, media, session=db_session, settings=settings, dry_run=False
    )
    photo = _author(db_session, "legacy-author-10").photo_path

    second = run_author_import(
        dump, media, session=db_session, settings=settings, dry_run=False
    )

    assert second.migrated["photos"] == 0
    assert second.reconciliation["photos"]["alreadyPresent"] == 1
    assert second.reconciliation["photos"]["ok"] is True
    assert _author(db_session, "legacy-author-10").photo_path == photo


def test_existing_unsanitized_bio_is_repaired(
    tmp_path: Path, db_session: Session
) -> None:
    dump, media = _fixtures(tmp_path)
    settings = media_settings(tmp_path)
    # The Story-3.1 import may have stored the raw legacy markup before 1.14.
    catalog.create_author(
        db_session,
        slug="legacy-author-10",
        name_ar="عبد الله المرابط",
        bio="<p>سيرة <script>alert(1)</script><strong>موثقة</strong></p>",
    )
    db_session.commit()

    run_author_import(
        dump, media, session=db_session, settings=settings, dry_run=False
    )

    repaired = _author(db_session, "legacy-author-10")
    assert repaired.bio is not None
    assert "<script>" not in repaired.bio
    assert "alert" not in repaired.bio
    assert "<strong>موثقة</strong>" in repaired.bio


@requires_legacy_dump
def test_real_dump_reconciles_70_photos_and_493_bios(
    tmp_path: Path, db_session: Session
) -> None:
    settings = media_settings(tmp_path)

    report = run_author_import(
        LEGACY_DUMP,
        LEGACY_MEDIA,
        session=db_session,
        settings=settings,
        dry_run=False,
        run_audit=True,
    )

    assert report.source_counts["authors"] == 989
    assert report.source_counts["photos"] == 70
    assert report.source_counts["photoFilesPresent"] == 70
    assert report.source_counts["photoFilesMissing"] == 0
    assert report.source_counts["bios"] == 493
    assert report.reconciliation["photos"] == {
        "source": 70,
        "migrated": 70,
        "alreadyPresent": 0,
        "skipped": 0,
        "ok": True,
    }
    assert report.reconciliation["bios"]["source"] == 493
    assert report.reconciliation["bios"]["stored"] == 493
    assert report.reconciliation["bios"]["ok"] is True
    assert report.reconciliation["emptyBios"]["source"] == 496
    assert report.reconciliation["emptyBios"]["storedEmpty"] == 496
    assert report.reconciliation["emptyBios"]["ok"] is True
    assert report.audit is not None
    assert report.audit["publishedAssets"] == 70
    assert report.audit["missing"] == 0

    assert int(db_session.scalar(select(func.count(Author.id))) or 0) == 989
    assert (
        int(
            db_session.scalar(
                select(func.count(Author.id)).where(Author.photo_path.is_(None))
            )
            or 0
        )
        == 919
    )
