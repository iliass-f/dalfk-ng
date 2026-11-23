"""Legacy Django 2.0 catalog import (Story 3.1 / FR-14).

Reads the PostgreSQL dump directly (no database restore required), remaps each
legacy ``books_book`` row into the books-as-unique-editions schema, and writes a
report that accounts for every row. The default mode is a **dry run**: parsing,
validation and planning touch no database at all; ``--apply`` performs the
writes. Re-running is safe because every imported entity uses a deterministic
``legacy-*`` natural key.

What is remapped: title (verbatim, mixed Arabic/French intact), description,
authors (M2M, ordered), category, dimensions (cm → mm), price (MAD → integer
centimes), stock/published state, ISBN, page count, print year, and publisher
attribution (our own imprint → published_by; another publisher → distributed_for
with its exact free-text name).

What is deliberately left to later stories: media (3.2) and canonical 301 URLs
(3.3). A skipped row is always listed with a reason; an empty skip list is an
explicit result in the report.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from app.models.catalog import Author, Book, Category, Edition
from app.models.enums import AttributionKind, LegalRole, StockState
from app.services import catalog
from app.services import description as description_service
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

OWN_PUBLISHER_HINTS = ("دار الأفاق", "دار الآفاق", "دار الافاق", "دارالافاق", "دار أفق")
DEFAULT_SAMPLE_SIZE = 50
COPY_RE = re.compile(r"^COPY public\.([a-z_]+) \((.*?)\) FROM stdin;$")
_SLUG_DROP = re.compile(r"[^a-z0-9]+")


# --------------------------------------------------------------------------
# PostgreSQL COPY parsing
# --------------------------------------------------------------------------


_COPY_ESCAPES = {
    "t": "\t",
    "n": "\n",
    "r": "\r",
    "b": "\b",
    "f": "\f",
    "v": "\v",
    "\\": "\\",
}


def _split_copy_row(line: str) -> list[str | None]:
    """Split one COPY row on tabs, honouring backslash escapes and ``\\N``."""
    raw_fields: list[str] = []
    buffer: list[str] = []
    escaped = False
    for char in line:
        if escaped:
            buffer.append("\\" + char)
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == "\t":
            raw_fields.append("".join(buffer))
            buffer = []
        else:
            buffer.append(char)
    if escaped:
        buffer.append("\\")
    raw_fields.append("".join(buffer))

    values: list[str | None] = []
    for raw in raw_fields:
        if raw == r"\N":
            values.append(None)
            continue
        out: list[str] = []
        index = 0
        while index < len(raw):
            if raw[index] == "\\" and index + 1 < len(raw):
                out.append(_COPY_ESCAPES.get(raw[index + 1], raw[index + 1]))
                index += 2
            else:
                out.append(raw[index])
                index += 1
        values.append("".join(out))
    return values


def parse_dump(path: Path | str) -> dict[str, list[dict[str, str | None]]]:
    """Extract every ``COPY public.<table>`` block from a pg_dump file."""
    tables: dict[str, list[dict[str, str | None]]] = {}
    current: str | None = None
    columns: list[str] = []

    with Path(path).open("r", encoding="utf-8", errors="strict") as handle:
        for raw_line in handle:
            line = raw_line.rstrip("\r\n")
            if current is None:
                match = COPY_RE.match(line)
                if match:
                    table_name = match.group(1)
                    current = table_name
                    columns = [part.strip() for part in match.group(2).split(",")]
                    tables.setdefault(table_name, [])
                continue
            if line == "\\.":
                current = None
                columns = []
                continue
            values = _split_copy_row(line)
            tables[current].append(dict(zip(columns, values, strict=True)))
    return tables


# --------------------------------------------------------------------------
# Row helpers
# --------------------------------------------------------------------------


def _text(row: dict[str, str | None], key: str) -> str:
    value = row.get(key)
    return value.strip() if isinstance(value, str) else ""


def _optional(row: dict[str, str | None], key: str) -> str | None:
    value = _text(row, key)
    return value or None


def _int(row: dict[str, str | None], key: str) -> int | None:
    value = _text(row, key)
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _bool(row: dict[str, str | None], key: str) -> bool:
    return _text(row, key) in {"t", "true", "1", "yes"}


def _price_centimes(raw: str) -> int | None:
    if not raw:
        return None
    try:
        amount = Decimal(raw)
    except InvalidOperation:
        return None
    if amount < 0:
        return None
    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _ascii_slug(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    ascii_text = decomposed.encode("ascii", "ignore").decode("ascii")
    slug = _SLUG_DROP.sub("-", ascii_text.lower()).strip("-")
    return slug[:90]


def _print_date(row: dict[str, str | None]) -> date | None:
    year = _int(row, "date_published")
    if year is None or not (1900 <= year <= 2100):
        return None
    return date(year, 1, 1)


def _dimension_mm(value: int | None) -> int | None:
    """Legacy dimensions are centimetres (24 × 17); new schema stores mm."""
    if value is None or value <= 0:
        return None
    return value * 10 if value < 100 else value


def _attribution(publisher_name: str | None) -> tuple[AttributionKind, str | None]:
    if not publisher_name or any(
        hint in publisher_name for hint in OWN_PUBLISHER_HINTS
    ):
        return AttributionKind.PUBLISHED_BY, None
    return AttributionKind.DISTRIBUTED_FOR, publisher_name


def _category_slug(legacy_id: int, name: str) -> str:
    suffix = _ascii_slug(name)
    return f"legacy-cat-{legacy_id}" + (f"-{suffix}" if suffix else "")


def _author_slug(legacy_id: int, name: str) -> str:
    suffix = _ascii_slug(name)
    return f"legacy-author-{legacy_id}" + (f"-{suffix}" if suffix else "")


def edition_slug(legacy_id: int, title: str) -> str:
    suffix = _ascii_slug(title)
    return f"legacy-{legacy_id}" + (f"-{suffix}" if suffix else "")


# --------------------------------------------------------------------------
# Plan + report
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class PlannedBook:
    legacy_id: int
    title: str
    description: str | None
    category_slug: str
    author_ids: tuple[int, ...]
    author_slugs: tuple[str, ...]
    attribution_kind: AttributionKind
    attribution_name: str | None
    price_centimes: int
    print_date: date | None
    stock_state: StockState
    is_published: bool
    isbn: str | None
    page_count: int | None
    width_mm: int | None
    height_mm: int | None
    slug: str


@dataclass(frozen=True)
class SkippedRow:
    table: str
    legacy_id: int | None
    reason: str


@dataclass
class ImportReport:
    dump: str
    dry_run: bool
    source_counts: dict[str, int] = field(default_factory=dict)
    imported: dict[str, int] = field(default_factory=dict)
    skipped: list[SkippedRow] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    reconciliation: dict[str, dict[str, Any]] = field(default_factory=dict)
    spot_check: list[dict[str, Any]] = field(default_factory=list)
    already_present: int = 0
    planned_books: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "dump": self.dump,
            "dryRun": self.dry_run,
            "sourceCounts": self.source_counts,
            "imported": self.imported,
            "plannedBooks": self.planned_books,
            "alreadyPresent": self.already_present,
            "skipped": [
                {
                    "table": item.table,
                    "legacyId": item.legacy_id,
                    "reason": item.reason,
                }
                for item in self.skipped
            ],
            "skippedCount": len(self.skipped),
            "warnings": self.warnings,
            "reconciliation": self.reconciliation,
            "spotCheck": self.spot_check,
        }


def _rows_by_id(
    rows: list[dict[str, str | None]],
) -> dict[int, dict[str, str | None]]:
    keyed: dict[int, dict[str, str | None]] = {}
    for row in rows:
        legacy_id = _int(row, "id")
        if legacy_id is not None:
            keyed[legacy_id] = row
    return keyed


def _build_plans(
    tables: dict[str, list[dict[str, str | None]]],
) -> tuple[list[PlannedBook], dict[str, Any], ImportReport]:
    report = ImportReport(dump="", dry_run=True)
    categories = _rows_by_id(tables.get("categories_category", []))
    authors = _rows_by_id(tables.get("authors_author", []))
    publishers = _rows_by_id(tables.get("publishers_publisher", []))

    author_slugs = {
        legacy_id: _author_slug(legacy_id, _text(row, "name"))
        for legacy_id, row in authors.items()
    }
    category_slugs = {
        legacy_id: _category_slug(legacy_id, _text(row, "name"))
        for legacy_id, row in categories.items()
    }

    authors_by_book: dict[int, list[int]] = {}
    for row in sorted(
        tables.get("books_book_authors", []),
        key=lambda item: _int(item, "id") or 0,
    ):
        book_id = _int(row, "book_id")
        author_id = _int(row, "author_id")
        if book_id is None or author_id is None:
            continue
        if author_id not in authors:
            relation_id = _int(row, "id")
            report.skipped.append(
                SkippedRow(
                    "books_book_authors",
                    relation_id,
                    f"author {author_id} does not exist in the dump",
                )
            )
            continue
        authors_by_book.setdefault(book_id, []).append(author_id)

    plans: list[PlannedBook] = []
    for row in sorted(
        tables.get("books_book", []), key=lambda item: _int(item, "id") or 0
    ):
        legacy_id = _int(row, "id")
        if legacy_id is None:
            report.skipped.append(
                SkippedRow("books_book", None, "missing primary key")
            )
            continue
        title = _text(row, "title")
        if not title:
            report.skipped.append(
                SkippedRow("books_book", legacy_id, "empty title")
            )
            continue

        category_id = _int(row, "category_id")
        if category_id is None or category_id not in categories:
            report.skipped.append(
                SkippedRow(
                    "books_book",
                    legacy_id,
                    f"category {category_id!r} does not exist in the dump",
                )
            )
            continue

        price = _price_centimes(_text(row, "price"))
        if price is None:
            report.skipped.append(
                SkippedRow(
                    "books_book",
                    legacy_id,
                    f"price {_text(row, 'price')!r} is not a non-negative amount",
                )
            )
            continue

        is_published = _bool(row, "is_published")
        if not is_published:
            stock = StockState.UNKNOWN
        elif _bool(row, "is_available"):
            stock = StockState.AVAILABLE
        else:
            stock = StockState.OUT_OF_PRINT

        publisher_id = _int(row, "publisher_id")
        publisher_name = (
            _text(publishers[publisher_id], "name")
            if publisher_id is not None and publisher_id in publishers
            else None
        )
        if publisher_id is not None and publisher_id not in publishers:
            report.warnings.append(
                f"books_book {legacy_id}: publisher {publisher_id} is missing; "
                f"the work is treated as our own imprint"
            )
        attribution_kind, attribution_name = _attribution(publisher_name)

        book_author_ids = tuple(authors_by_book.get(legacy_id, []))
        page_count = _int(row, "pages")
        plans.append(
            PlannedBook(
                legacy_id=legacy_id,
                title=title,
                description=_optional(row, "description"),
                category_slug=category_slugs[category_id],
                author_ids=book_author_ids,
                author_slugs=tuple(
                    author_slugs[author_id] for author_id in book_author_ids
                ),
                attribution_kind=attribution_kind,
                attribution_name=attribution_name,
                price_centimes=price,
                print_date=_print_date(row),
                stock_state=stock,
                is_published=is_published,
                isbn=_optional(row, "isbn"),
                page_count=page_count if page_count and page_count > 0 else None,
                width_mm=_dimension_mm(_int(row, "x_dimension")),
                height_mm=_dimension_mm(_int(row, "y_dimension")),
                slug=edition_slug(legacy_id, title),
            )
        )

    raw_active_books = sum(
        1
        for row in tables.get("books_book", [])
        if _bool(row, "is_published")
    )
    report.source_counts = {
        "books": len(tables.get("books_book", [])),
        "activeBooks": raw_active_books,
        "authors": len(authors),
        "categories": len(categories),
        "bookAuthors": sum(len(ids) for ids in authors_by_book.values()),
        "publishers": len(publishers),
    }
    context = {
        "authors": authors,
        "author_slugs": author_slugs,
        "categories": categories,
        "category_slugs": category_slugs,
    }
    return plans, context, report


def _apply(
    session: Session,
    plans: list[PlannedBook],
    context: dict[str, Any],
    report: ImportReport,
) -> None:
    categories: dict[str, Category] = {}
    for legacy_id, row in context["categories"].items():
        slug = context["category_slugs"][legacy_id]
        category = session.scalar(select(Category).where(Category.slug == slug))
        if category is None:
            category = catalog.create_category(
                session, slug=slug, name_ar=_text(row, "name")
            )
        categories[slug] = category

    authors: dict[int, Author] = {}
    for legacy_id, row in context["authors"].items():
        slug = context["author_slugs"][legacy_id]
        author = session.scalar(select(Author).where(Author.slug == slug))
        if author is None:
            author = catalog.create_author(
                session,
                slug=slug,
                name_ar=_text(row, "name"),
                # Story 1.14: legacy bios are user-supplied markup; store the
                # nh3 allow-listed HTML, never the raw legacy body.
                bio=description_service.sanitize_description(
                    _optional(row, "description")
                ),
            )
        authors[legacy_id] = author

    created = 0
    for plan in plans:
        existing = session.scalar(
            select(Edition.id).where(Edition.slug == plan.slug)
        )
        if existing is not None:
            report.already_present += 1
            continue

        category = categories.get(plan.category_slug)
        if category is None:  # pragma: no cover - plans only use known categories
            report.skipped.append(
                SkippedRow("books_book", plan.legacy_id, "category vanished")
            )
            continue
        book_authors = [authors[author_id] for author_id in plan.author_ids]
        book = catalog.create_book(
            session,
            title_ar=plan.title,
            description=plan.description,
            category=category,
            authors=book_authors,
            attribution_kind=plan.attribution_kind,
            attribution_name=plan.attribution_name,
            legal_role=LegalRole.DOCTRINE,
        )
        edition = catalog.create_edition(
            session,
            book,
            slug=plan.slug,
            edition_number=1,
            price_centimes=plan.price_centimes,
            print_date=plan.print_date,
            stock_state=plan.stock_state,
            isbn=plan.isbn,
            page_count=plan.page_count,
            width_mm=plan.width_mm,
            height_mm=plan.height_mm,
        )
        if plan.is_published:
            catalog.publish_edition(session, edition)
            catalog.set_current_edition(session, edition)
        created += 1
        if created % 100 == 0:
            session.flush()

    report.imported = {
        "books": created,
        "editions": created,
        "authors": len(authors),
        "categories": len(categories),
    }


def _reconcile(
    session: Session,
    plans: list[PlannedBook],
    context: dict[str, Any],
    source_active_books: int,
) -> dict[str, dict[str, Any]]:
    active_slugs = [plan.slug for plan in plans if plan.is_published]
    author_slugs = list(context["author_slugs"].values())
    category_slugs = list(context["category_slugs"].values())

    active_matched = int(
        session.scalar(
            select(func.count(Edition.id)).where(
                Edition.slug.in_(active_slugs),
                Edition.is_published.is_(True),
            )
        )
        or 0
    )
    authors_matched = int(
        session.scalar(
            select(func.count(Author.id)).where(Author.slug.in_(author_slugs))
        )
        or 0
    )
    categories_matched = int(
        session.scalar(
            select(func.count(Category.id)).where(
                Category.slug.in_(category_slugs)
            )
        )
        or 0
    )
    return {
        "activeBooks": {
            "source": source_active_books,
            "matched": active_matched,
            "ok": active_matched == source_active_books,
        },
        "authors": {
            "source": len(author_slugs),
            "matched": authors_matched,
            "ok": authors_matched == len(author_slugs),
        },
        "categories": {
            "source": len(category_slugs),
            "matched": categories_matched,
            "ok": categories_matched == len(category_slugs),
        },
    }


def _spot_check(
    session: Session, plans: list[PlannedBook], sample_size: int
) -> list[dict[str, Any]]:
    active = [plan for plan in plans if plan.is_published]
    if not active or sample_size <= 0:
        return []
    step = max(1, len(active) // sample_size)
    sampled = active[::step][:sample_size]
    results: list[dict[str, Any]] = []
    for plan in sampled:
        edition = session.scalar(
            select(Edition)
            .where(Edition.slug == plan.slug)
            .options(
                selectinload(Edition.book).selectinload(Book.authors),
                selectinload(Edition.book).selectinload(Book.category),
            )
        )
        if edition is None:
            results.append(
                {
                    "legacyId": plan.legacy_id,
                    "slug": plan.slug,
                    "ok": False,
                    "differences": ["edition_missing"],
                }
            )
            continue
        differences: list[str] = []
        if edition.book.title_ar != plan.title:
            differences.append("title")
        if edition.price_centimes != plan.price_centimes:
            differences.append("price")
        if StockState(edition.stock_state) != plan.stock_state:
            differences.append("stock")
        category_slug = (
            edition.book.category.slug if edition.book.category is not None else None
        )
        if category_slug != plan.category_slug:
            differences.append("category")
        author_slugs = tuple(
            sorted(author.slug for author in edition.book.authors)
        )
        if author_slugs != tuple(sorted(plan.author_slugs)):
            differences.append("authors")
        results.append(
            {
                "legacyId": plan.legacy_id,
                "slug": plan.slug,
                "ok": not differences,
                "differences": differences,
            }
        )
    return results


def run_import(
    dump_path: Path | str,
    *,
    session: Session | None = None,
    dry_run: bool = True,
    sample_size: int = DEFAULT_SAMPLE_SIZE,
) -> ImportReport:
    """Parse the dump and either plan (default) or write the import."""
    if not dry_run and session is None:
        raise ValueError("an apply run requires a database session")

    tables = parse_dump(dump_path)
    plans, context, report = _build_plans(tables)
    report.dump = str(dump_path)
    report.dry_run = dry_run
    report.planned_books = len(plans)

    if dry_run:
        report.reconciliation = {
            "activeBooks": {
                "source": report.source_counts["activeBooks"],
                "matched": None,
                "ok": True,
                "note": "dry run — nothing written",
            },
            "authors": {
                "source": report.source_counts["authors"],
                "matched": None,
                "ok": True,
                "note": "dry run — nothing written",
            },
            "categories": {
                "source": report.source_counts["categories"],
                "matched": None,
                "ok": True,
                "note": "dry run — nothing written",
            },
        }
        report.spot_check = [
            {
                "legacyId": plan.legacy_id,
                "slug": plan.slug,
                "ok": True,
                "differences": [],
                "mode": "dry-run",
            }
            for plan in [item for item in plans if item.is_published][
                :sample_size
            ]
        ]
        return report

    assert session is not None  # the guard above + the dry-run return
    _apply(session, plans, context, report)
    session.flush()
    report.reconciliation = _reconcile(
        session, plans, context, report.source_counts["activeBooks"]
    )
    report.spot_check = _spot_check(session, plans, sample_size)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Import the legacy Django catalog (dry run by default)."
    )
    parser.add_argument("--dump", required=True, type=Path)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="write to the database (default: parse and report only)",
    )
    parser.add_argument("--report", type=Path, help="write the JSON report here")
    parser.add_argument("--sample-size", type=int, default=DEFAULT_SAMPLE_SIZE)
    args = parser.parse_args(argv)

    if args.apply:
        from app.db import session_scope

        with session_scope() as session:
            report = run_import(
                args.dump,
                session=session,
                dry_run=False,
                sample_size=args.sample_size,
            )
    else:
        report = run_import(args.dump, dry_run=True, sample_size=args.sample_size)

    payload = json.dumps(report.to_dict(), ensure_ascii=False, indent=2)
    if args.report:
        args.report.write_text(payload + "\n", encoding="utf-8")
    else:
        sys.stdout.write(payload + "\n")

    reconciled = all(
        item.get("ok", False) for item in report.reconciliation.values()
    )
    return 0 if reconciled else 1


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
