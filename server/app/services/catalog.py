"""Catalog services — the only place catalog state changes.

Every mutation here appends its ``change_log`` row in the same transaction, so
a commit either carries history or does not happen. The supersession graph is
rejected at save when an edge would close a cycle (FR-3); the failing call
leaves the session untouched.

Error messages are Arabic plain-language cause + next step (the UX error rule),
never a machine code alone or a stack trace.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.models.catalog import Author, Book, Category, Edition
from app.models.enums import AttributionKind, LegalRole, MediaKind, StockState
from app.services import change_log

_MEDIA_COLUMNS: dict[MediaKind, str] = {
    MediaKind.COVER_FRONT: "cover_front_path",
    MediaKind.COVER_BACK: "cover_back_path",
    MediaKind.SUMMARY: "summary_path",
}


class CatalogError(Exception):
    """A rejected catalog save, carrying the Arabic message shown to staff."""

    def __init__(self, message_ar: str, *, code: str = "catalog_error") -> None:
        super().__init__(message_ar)
        self.message_ar = message_ar
        self.code = code


def _require_persisted(record: Book | Edition | Author | Category) -> int:
    if record.id is None:
        raise CatalogError(
            "لم تُحفظ البيانات بعد. أعد المحاولة بعد حفظ السجل.",
            code="record_not_persisted",
        )
    return record.id


def _validate_price(price_centimes: int) -> int:
    if isinstance(price_centimes, bool) or not isinstance(price_centimes, int):
        raise CatalogError(
            "السعر يجب أن يُخزَّن بالدرهم الكامل (سنتيم صحيح). أدخل رقمًا صحيحًا.",
            code="price_not_integer",
        )
    if price_centimes < 0:
        raise CatalogError(
            "السعر لا يمكن أن يكون سالبًا. أدخل سعرًا صحيحًا.",
            code="price_negative",
        )
    return price_centimes


def _validate_attribution(
    kind: AttributionKind, attribution_name: str | None
) -> None:
    if kind in (AttributionKind.DISTRIBUTED_FOR, AttributionKind.CO_PUBLISHED) and (
        not attribution_name or not attribution_name.strip()
    ):
        raise CatalogError(
            "النشر لحساب جهة أخرى يتطلب ذكر اسمها. أدخل اسم الجهة.",
            code="attribution_name_required",
        )


def create_category(
    session: Session,
    *,
    slug: str,
    name_ar: str,
    name_fr: str | None = None,
    sort_order: int = 0,
    actor_id: int | None = None,
) -> Category:
    category = Category(slug=slug, name_ar=name_ar, name_fr=name_fr, sort_order=sort_order)
    session.add(category)
    session.flush()
    change_log.append(
        session,
        "category_created",
        actor_id=actor_id,
        payload={"category_id": category.id, "slug": slug},
    )
    return category


def create_author(
    session: Session,
    *,
    slug: str,
    name_ar: str,
    name_fr: str | None = None,
    bio: str | None = None,
    photo_path: str | None = None,
    actor_id: int | None = None,
) -> Author:
    author = Author(
        slug=slug,
        name_ar=name_ar,
        name_fr=name_fr,
        bio=bio,
        photo_path=photo_path,
    )
    session.add(author)
    session.flush()
    change_log.append(
        session,
        "author_created",
        actor_id=actor_id,
        payload={"author_id": author.id, "slug": slug},
    )
    return author


def create_book(
    session: Session,
    *,
    title_ar: str,
    title_fr: str | None = None,
    description: str | None = None,
    category: Category | None = None,
    authors: Iterable[Author] = (),
    attribution_kind: AttributionKind = AttributionKind.PUBLISHED_BY,
    attribution_name: str | None = None,
    legal_role: LegalRole = LegalRole.DOCTRINE,
    actor_id: int | None = None,
) -> Book:
    kind = AttributionKind(attribution_kind)
    _validate_attribution(kind, attribution_name)

    book = Book(
        title_ar=title_ar,
        title_fr=title_fr,
        description=description,
        category_id=category.id if category else None,
        attribution_kind=kind,
        attribution_name=attribution_name,
        legal_role=LegalRole(legal_role),
    )
    book.authors = list(authors)
    session.add(book)
    session.flush()

    change_log.append(
        session,
        "book_created",
        actor_id=actor_id,
        book_id=book.id,
        payload={
            "title_ar": title_ar,
            "category_id": category.id if category else None,
            "attribution_kind": kind.value,
        },
    )
    return book


def create_edition(
    session: Session,
    book: Book,
    *,
    slug: str,
    edition_number: int,
    price_centimes: int,
    print_date: date | None = None,
    stock_state: StockState = StockState.UNKNOWN,
    isbn: str | None = None,
    page_count: int | None = None,
    width_mm: int | None = None,
    height_mm: int | None = None,
    actor_id: int | None = None,
) -> Edition:
    _require_persisted(book)
    _validate_price(price_centimes)
    if edition_number < 1:
        raise CatalogError(
            "رقم الطبعة يجب أن يكون 1 أو أكثر. أدخل رقم الطبعة الصحيح.",
            code="edition_number_invalid",
        )

    edition = Edition(
        book_id=book.id,
        slug=slug,
        edition_number=edition_number,
        print_date=print_date,
        price_centimes=price_centimes,
        stock_state=StockState(stock_state),
        isbn=isbn,
        page_count=page_count,
        width_mm=width_mm,
        height_mm=height_mm,
    )
    session.add(edition)
    session.flush()

    change_log.append(
        session,
        "edition_created",
        actor_id=actor_id,
        book_id=book.id,
        edition_id=edition.id,
        payload={
            "slug": slug,
            "edition_number": edition_number,
            "price_centimes": price_centimes,
            "stock_state": StockState(stock_state).value,
        },
    )
    return edition


def set_media_path(
    session: Session,
    edition: Edition,
    media_kind: MediaKind | str,
    url: str,
    *,
    hash_value: str,
    watermark_verified: bool,
    actor_id: int | None = None,
) -> Edition:
    """Attach a pipeline-stored asset URL to the edition (Story 1.3).

    Only the media pipeline calls this, and only after the watermark was
    re-verified in the stored artifact — the catalog cannot point at an
    unwatermarked file.
    """
    edition_id = _require_persisted(edition)
    kind = MediaKind(media_kind)
    if not watermark_verified:
        raise CatalogError(
            "لا يمكن ربط ملف لم تُؤكَّد عليه علامة الحماية. أعد رفع الملف من جديد.",
            code="media_not_watermarked",
        )
    if not url.startswith("/media/") or ".." in url:
        raise CatalogError(
            "مسار الملف غير صالح. أعد رفع الملف من جديد.",
            code="media_path_invalid",
        )

    setattr(edition, _MEDIA_COLUMNS[kind], url)
    session.flush()
    change_log.append(
        session,
        "edition_media_updated",
        actor_id=actor_id,
        book_id=edition.book_id,
        edition_id=edition_id,
        payload={
            "media_kind": kind.value,
            "hash": hash_value,
            "watermark_verified": watermark_verified,
        },
    )
    return edition


def publish_edition(
    session: Session, edition: Edition, *, actor_id: int | None = None
) -> Edition:
    edition_id = _require_persisted(edition)
    if edition.is_published:
        return edition

    edition.is_published = True
    session.flush()
    change_log.append(
        session,
        "edition_published",
        actor_id=actor_id,
        book_id=edition.book_id,
        edition_id=edition_id,
        payload={"edition_number": edition.edition_number},
    )
    return edition


def unpublish_edition(
    session: Session, edition: Edition, *, actor_id: int | None = None
) -> Edition:
    edition_id = _require_persisted(edition)
    if not edition.is_published:
        return edition

    was_current = edition.is_current
    edition.is_published = False
    # A draft is never the public "current edition" truth.
    edition.is_current = False
    session.flush()
    change_log.append(
        session,
        "edition_unpublished",
        actor_id=actor_id,
        book_id=edition.book_id,
        edition_id=edition_id,
        payload={"edition_number": edition.edition_number, "was_current": was_current},
    )
    return edition


def set_stock_state(
    session: Session,
    edition: Edition,
    stock_state: StockState,
    *,
    actor_id: int | None = None,
) -> Edition:
    edition_id = _require_persisted(edition)
    try:
        new_state = StockState(stock_state)
    except ValueError as exc:
        raise CatalogError(
            "حالة المخزون غير معروفة. اختر: متوفر، متوفر طلبًا، أو نفدت.",
            code="stock_state_invalid",
        ) from exc

    old_state = edition.stock_state
    if old_state == new_state:
        return edition

    edition.stock_state = new_state
    session.flush()
    change_log.append(
        session,
        "stock_changed",
        actor_id=actor_id,
        book_id=edition.book_id,
        edition_id=edition_id,
        payload={"from": StockState(old_state).value, "to": new_state.value},
    )
    return edition


def set_supersedes(
    session: Session,
    edition: Edition,
    supersedes: Edition | None,
    *,
    actor_id: int | None = None,
) -> Edition:
    """Point ``edition`` at the older edition it replaces, enforcing acyclicity.

    The check runs before any attribute is assigned, so a rejected save writes
    nothing — not even a log row (FR-3, Story 1.2).
    """
    edition_id = _require_persisted(edition)

    if supersedes is not None:
        supersedes_id = _require_persisted(supersedes)
        if supersedes_id == edition_id:
            raise CatalogError(
                "لا يمكن أن تحلّ الطبعة محل نفسها. اختر الطبعة السابقة.",
                code="supersession_self",
            )
        if supersedes.book_id != edition.book_id:
            raise CatalogError(
                "لا يمكن ربط طبعات من كتب مختلفة. الطبعات المترابطة تنتمي إلى الكتاب نفسه.",
                code="supersession_cross_book",
            )
        if _would_create_cycle(edition, supersedes):
            raise CatalogError(
                "لا يمكن حفظ هذا الترابط: سيُنشئ حلقة في سلسلة الطبعات. "
                "اختر طبعة لا تعود إلى هذه الطبعة.",
                code="supersession_cycle",
            )

    old_supersedes_id = edition.supersedes_edition_id
    edition.supersedes = supersedes
    session.flush()
    change_log.append(
        session,
        "edition_superseded",
        actor_id=actor_id,
        book_id=edition.book_id,
        edition_id=edition_id,
        payload={
            "from_edition_id": old_supersedes_id,
            "to_edition_id": supersedes.id if supersedes else None,
        },
    )
    return edition


def set_current_edition(
    session: Session, edition: Edition, *, actor_id: int | None = None
) -> Edition:
    """Mark exactly one edition of a work as current (FR-2/FR-8)."""
    edition_id = _require_persisted(edition)
    if not edition.is_published:
        raise CatalogError(
            "لا يمكن تعيين طبعة غير منشورة كطبعة حالية. انشر الطبعة أولًا.",
            code="current_edition_not_published",
        )
    if edition.is_current:
        return edition

    # Clear siblings first so the partial unique index never sees two currents.
    session.execute(
        update(Edition)
        .where(Edition.book_id == edition.book_id, Edition.id != edition_id)
        .values(is_current=False)
        .execution_options(synchronize_session="fetch")
    )
    edition.is_current = True
    session.flush()

    change_log.append(
        session,
        "current_edition_changed",
        actor_id=actor_id,
        book_id=edition.book_id,
        edition_id=edition_id,
        payload={"edition_number": edition.edition_number},
    )
    return edition


def _would_create_cycle(edition: Edition, supersedes: Edition) -> bool:
    """Walk the older edition's chain; reaching ``edition`` would close a loop."""
    seen: set[int] = set()
    cursor: Edition | None = supersedes
    while cursor is not None:
        if cursor.id == edition.id:
            return True
        if cursor.id in seen:
            # Pre-existing corruption: refuse to extend it rather than spin.
            return True
        if cursor.id is not None:
            seen.add(cursor.id)
        cursor = cursor.supersedes
    return False
