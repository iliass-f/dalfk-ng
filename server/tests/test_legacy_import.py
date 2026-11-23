"""Story 3.1 — legacy dump remap, dry-run report, reconciliation and spot check."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from app.models.catalog import Author, Category, Edition
from app.models.enums import AttributionKind, StockState
from migration.import_legacy import parse_dump, run_import
from sqlalchemy import func, select
from sqlalchemy.orm import Session

# The real legacy dump is a gitignored local artifact (see .gitignore); CI
# checkouts do not have it, so the real-dump tests skip there instead of
# failing. Locally (where the dump exists) they still run for real.
LEGACY_DUMP = Path(__file__).resolve().parents[2] / "legacy_backup" / "daralafak_2026_11_22_21_35_27.sql"
requires_legacy_dump = pytest.mark.skipif(
    not LEGACY_DUMP.exists(),
    reason="real legacy dump not present in this checkout (skipped on CI)",
)

CATEGORIES = """COPY public.categories_category (id, name) FROM stdin;
1\tالقانون المدني
2\tقانون الشغل
\\.
"""

AUTHORS = """COPY public.authors_author (id, name, description) FROM stdin;
10\tعبد الله المرابط\tأستاذ القانون المدني.
11\tJean-Luc Martin\tProfesseur de droit comparé.
\\.
"""

PUBLISHERS = """COPY public.publishers_publisher (id, name) FROM stdin;
4\tمكتبة دار الأفاق المغربية
7\tمكتبة الرشاد
\\.
"""

BOOKS = """COPY public.books_book (id, title, isbn, edition, description, price, y_dimension, x_dimension, pages, is_published, is_available, date_published, category_id, publisher_id, serie_number) FROM stdin;
1\tالقانون المدني المغربي\t9789954120193\t2024\t<p>شرح تحليلي\\nلأحكام القانون المدني.</p>\t100.00\t24\t17\t610\tt\tt\t2020\t1\t4\t\\N
2\tTRAITE DE PROCÉDURE PÉNALE\t9789920391481\t2020\t<p>Cet ouvrage traite la procédure.</p>\t150.50\t24\t17\t560\tt\tf\t2019\t1\t7\t\\N
3\tقانون الشغل — مسودة\t2020PE0002\t2021\t<p>مسودة قيد الإعداد.</p>\t65.00\t24\t17\t198\tf\tt\t2021\t2\t7\t\\N
\\.
"""

BOOK_AUTHORS = """COPY public.books_book_authors (id, book_id, author_id) FROM stdin;
1\t1\t10
2\t1\t11
3\t2\t11
\\.
"""

INVALID_BOOKS = """COPY public.books_book (id, title, isbn, edition, description, price, y_dimension, x_dimension, pages, is_published, is_available, date_published, category_id, publisher_id, serie_number) FROM stdin;
4\tكتاب بتصنيف مفقود\t\\N\t2020\t<p>لا يمكن ربطه.</p>\t70.00\t24\t17\t100\tt\tt\t2020\t999\t4\t\\N
5\t   \t\\N\t2020\t<p>عنوان فارغ.</p>\t10.00\t24\t17\t10\tt\tt\t2020\t1\t4\t\\N
\\.
"""

INVALID_BOOK_AUTHORS = """COPY public.books_book_authors (id, book_id, author_id) FROM stdin;
4\t4\t10
5\t5\t10
\\.
"""


def _write_dump(path: Path, *, with_invalid: bool = False) -> Path:
    parts = [CATEGORIES, AUTHORS, PUBLISHERS, BOOKS, BOOK_AUTHORS]
    if with_invalid:
        parts.extend([INVALID_BOOKS, INVALID_BOOK_AUTHORS])
    path.write_text("\n".join(parts), encoding="utf-8")
    return path


def test_copy_parser_handles_nulls_and_escapes(tmp_path: Path) -> None:
    tables = parse_dump(_write_dump(tmp_path / "clean.sql"))
    assert tables["books_book"][0]["serie_number"] is None
    assert tables["books_book"][0]["title"] == "القانون المدني المغربي"
    description = tables["books_book"][0]["description"]
    assert description is not None
    assert "لأحكام" in description
    assert "\n" in description


def test_dry_run_touches_no_tables_and_reports_every_row(
    tmp_path: Path, db_session: Session
) -> None:
    dump = _write_dump(tmp_path / "clean.sql")
    report = run_import(dump, session=db_session, dry_run=True)

    assert report.dry_run is True
    assert report.source_counts["books"] == 3
    assert report.source_counts["activeBooks"] == 2
    assert report.planned_books == 3
    assert report.skipped == []
    assert len(report.spot_check) == 2
    assert all(item["ok"] for item in report.spot_check)
    assert all(
        item["note"] == "dry run — nothing written"
        for item in report.reconciliation.values()
    )

    session = db_session
    assert int(session.scalar(select(func.count(Edition.id))) or 0) == 0
    assert int(session.scalar(select(func.count(Category.id))) or 0) == 0


def test_apply_remaps_truth_and_reconciles(
    tmp_path: Path, db_session: Session
) -> None:
    dump = _write_dump(tmp_path / "clean.sql")
    report = run_import(dump, session=db_session, dry_run=False)
    db_session.commit()

    assert report.imported["books"] == 3
    assert report.imported["editions"] == 3
    assert report.imported["authors"] == 2
    assert report.imported["categories"] == 2
    assert report.skipped == []
    assert all(item["ok"] for item in report.reconciliation.values()), report.reconciliation
    assert len(report.spot_check) == 2
    assert all(item["ok"] for item in report.spot_check)

    session = db_session
    edition = session.scalar(
        select(Edition).where(Edition.slug.like("legacy-1%"))
    )
    assert edition is not None
    assert edition.slug == "legacy-1"
    assert edition.book.title_ar == "القانون المدني المغربي"
    assert edition.book.description is not None
    assert "تحليلي" in edition.book.description
    assert edition.price_centimes == 10000
    assert edition.width_mm == 170 and edition.height_mm == 240
    assert edition.page_count == 610
    assert edition.isbn == "9789954120193"
    assert edition.print_date == date(2020, 1, 1)
    assert StockState(edition.stock_state) is StockState.AVAILABLE
    assert edition.is_published is True and edition.is_current is True
    assert edition.book.attribution_kind == AttributionKind.PUBLISHED_BY
    assert edition.book.attribution_name is None
    assert sorted(author.name_ar for author in edition.book.authors) == sorted(
        ["عبد الله المرابط", "Jean-Luc Martin"]
    )
    assert edition.book.category is not None

    french = session.scalar(select(Edition).where(Edition.slug.like("legacy-2%")))
    assert french is not None
    assert french.book.title_ar == "TRAITE DE PROCÉDURE PÉNALE"
    assert french.price_centimes == 15050
    assert StockState(french.stock_state) is StockState.OUT_OF_PRINT
    assert french.book.attribution_kind == AttributionKind.DISTRIBUTED_FOR
    assert french.book.attribution_name == "مكتبة الرشاد"

    draft = session.scalar(select(Edition).where(Edition.slug.like("legacy-3%")))
    assert draft is not None
    assert draft.is_published is False and draft.is_current is False
    assert StockState(draft.stock_state) is StockState.UNKNOWN

    # Re-running is idempotent: the deterministic legacy-* keys match.
    again = run_import(dump, session=db_session, dry_run=False)
    db_session.commit()
    assert again.imported["books"] == 0
    assert again.already_present == 3
    assert int(session.scalar(select(func.count(Edition.id))) or 0) == 3
    assert int(session.scalar(select(func.count(Author.id))) or 0) == 2


def test_unmappable_rows_are_reported_with_reasons(
    tmp_path: Path, db_session: Session
) -> None:
    dump = _write_dump(tmp_path / "dirty.sql", with_invalid=True)
    report = run_import(dump, session=db_session, dry_run=False)
    db_session.commit()

    assert report.source_counts["books"] == 5
    assert report.planned_books == 3
    reasons = {item.legacy_id: item.reason for item in report.skipped}
    assert 4 in reasons and "category 999" in reasons[4]
    assert 5 in reasons and "empty title" in reasons[5]
    assert len(report.skipped) == 2
    # The skipped active books are not silently counted as reconciled.
    assert report.reconciliation["activeBooks"]["source"] == 4
    assert report.reconciliation["activeBooks"]["matched"] == 2
    assert report.reconciliation["activeBooks"]["ok"] is False


@requires_legacy_dump
def test_real_dump_is_dry_run_safe() -> None:
    report = run_import(LEGACY_DUMP, dry_run=True)
    assert report.source_counts["books"] > 2000
    assert report.source_counts["authors"] > 900
    assert report.source_counts["categories"] > 200
    assert report.skipped == []
    assert report.planned_books == report.source_counts["books"]


@requires_legacy_dump
def test_real_dump_apply_reconciles_and_passes_50_book_spot_check(
    db_session: Session,
) -> None:
    report = run_import(LEGACY_DUMP, session=db_session, dry_run=False, sample_size=50)
    db_session.commit()

    assert report.imported["books"] == report.source_counts["books"]
    assert report.skipped == []
    assert all(item["ok"] for item in report.reconciliation.values())
    assert len(report.spot_check) == 50
    assert all(item["ok"] for item in report.spot_check)
    assert int(db_session.scalar(select(func.count(Edition.id))) or 0) == report.planned_books
