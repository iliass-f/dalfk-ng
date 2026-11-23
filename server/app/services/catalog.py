"""Catalog services — the only place catalog state changes.

Every mutation here appends its ``change_log`` row in the same transaction, so
a commit either carries history or does not happen. The supersession graph is
rejected at save when an edge would close a cycle (FR-3); the failing call
leaves the session untouched.

Error messages are Arabic plain-language cause + next step (the UX error rule),
never a machine code alone or a stack trace.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import UTC, date, datetime

from sqlalchemy import select, update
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
    """A rejected catalog save, carrying the Arabic message shown to staff.

    ``field`` names the form control the message belongs beneath (Story 2.3's
    UX rule: errors render at the field, not in a distant banner). It stays
    optional because non-form callers (seed, media) have no field to mark.
    """

    def __init__(
        self,
        message_ar: str,
        *,
        code: str = "catalog_error",
        field: str | None = None,
    ) -> None:
        super().__init__(message_ar)
        self.message_ar = message_ar
        self.code = code
        self.field = field


def _require_persisted(record: Book | Edition | Author | Category) -> int:
    if record.id is None:
        raise CatalogError(
            "لم تُحفظ البيانات بعد. أعد المحاولة بعد حفظ السجل.",
            code="record_not_persisted",
        )
    return record.id


def _validate_price(price_centimes: int, *, field: str | None = None) -> int:
    if isinstance(price_centimes, bool) or not isinstance(price_centimes, int):
        raise CatalogError(
            "السعر يجب أن يُخزَّن بالدرهم الكامل (سنتيم صحيح). أدخل رقمًا صحيحًا.",
            code="price_not_integer",
            field=field,
        )
    if price_centimes < 0:
        raise CatalogError(
            "السعر لا يمكن أن يكون سالبًا. أدخل سعرًا صحيحًا.",
            code="price_negative",
            field=field,
        )
    return price_centimes


def _validate_attribution(
    kind: AttributionKind,
    attribution_name: str | None,
    *,
    field: str | None = None,
) -> None:
    if kind in (AttributionKind.DISTRIBUTED_FOR, AttributionKind.CO_PUBLISHED) and (
        not attribution_name or not attribution_name.strip()
    ):
        raise CatalogError(
            "النشر لحساب جهة أخرى يتطلب ذكر اسمها. أدخل اسم الجهة.",
            code="attribution_name_required",
            field=field,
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


def update_author_profile(
    session: Session,
    author: Author,
    *,
    bio: str | None,
    actor_id: int | None = None,
) -> Author:
    """Update an author's sanitized bio (Story 1.14).

    The importer stores the nh3 allow-listed HTML; a no-op change writes no
    history. The payload records only that a bio exists — never the body.
    """
    author_id = _require_persisted(author)
    if author.bio == bio:
        return author
    author.bio = bio
    session.flush()
    change_log.append(
        session,
        "author_profile_updated",
        actor_id=actor_id,
        payload={"author_id": author_id, "has_bio": bool(bio)},
    )
    return author


def set_author_photo(
    session: Session,
    author: Author,
    url: str,
    *,
    hash_value: str,
    verified: bool,
    actor_id: int | None = None,
) -> Author:
    """Attach a pipeline-stored portrait to the author (Story 1.14).

    A portrait is not a published scan, so the gate is the pipeline's
    post-store verification (the image reopened at the expected size), not a
    watermark. Only the media pipeline may call this.
    """
    author_id = _require_persisted(author)
    if not verified:
        raise CatalogError(
            "لم يُتحقّق من صورة المؤلف بعد. أعد رفع الصورة من جديد.",
            code="author_photo_not_verified",
        )
    if not url.startswith("/media/authors/") or ".." in url:
        raise CatalogError(
            "مسار صورة المؤلف غير صالح. أعد رفع الصورة من جديد.",
            code="author_photo_path_invalid",
        )
    if author.photo_path == url:
        return author
    author.photo_path = url
    session.flush()
    change_log.append(
        session,
        "author_photo_updated",
        actor_id=actor_id,
        payload={
            "author_id": author_id,
            "hash": hash_value,
            "verified": verified,
        },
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


_SLUG_PRINT_YEAR = re.compile(r"-\d{4}$")


def _unique_edition_slug(session: Session, base: str) -> str:
    """A public slug that is unique without asking staff to invent one."""
    candidate = base
    suffix = 2
    while (
        session.scalar(select(Edition.id).where(Edition.slug == candidate))
        is not None
    ):
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


def _clone_slug(session: Session, source: Edition) -> str:
    """Derive a readable clone URL: this year replaces the source's print year.

    The public page is an edition page, so the clone needs its own canonical
    slug immediately. Stripping a trailing four-digit year keeps titles like
    ``code-civil-marocain`` readable instead of stacking suffixes forever; a
    same-year second clone gets a numeric suffix.
    """
    base = _SLUG_PRINT_YEAR.sub("", source.slug) or source.slug
    return _unique_edition_slug(session, f"{base}-{datetime.now(UTC).year}")


def clone_edition(
    session: Session,
    source: Edition,
    *,
    slug: str | None = None,
    actor_id: int | None = None,
) -> Edition:
    """Create a draft edition from a published one (Story 2.4 / FR-9).

    What stays true is copied: the work (title/authors/category live on the
    book), price, and the physical dimensions. What the new printing must not
    inherit: the old ISBN, print date, page count, stock availability, media
    (the moat assets belong to the edition they watermark), publication state,
    and current-edition truth. The predecessor relation is written now so the
    clone carries its lineage through editing; publication activates the graph.
    """
    source_id = _require_persisted(source)
    if not source.is_published:
        raise CatalogError(
            "لا يمكن نسخ طبعة غير منشورة. انشرها أولًا، أو حرّرها مباشرة.",
            code="clone_source_unpublished",
        )

    book = source.book
    next_number = max(
        (candidate.edition_number for candidate in book.editions),
        default=source.edition_number,
    ) + 1
    clone_slug = _unique_edition_slug(session, slug) if slug else _clone_slug(session, source)

    clone = Edition(
        slug=clone_slug,
        edition_number=next_number,
        # A new printing is dated by its colophon, not by the old edition's.
        print_date=None,
        price_centimes=source.price_centimes,
        # Neutral until staff confirm the new printing (AC: never the old
        # availability, never a "for sale" claim on arrival).
        stock_state=StockState.UNKNOWN,
        isbn=None,
        page_count=None,
        width_mm=source.width_mm,
        height_mm=source.height_mm,
        # Covers/summary stay empty: Story 2.5 captures the new edition's own
        # jacket pair and watermark at ingest.
        is_current=False,
        is_published=False,
    )
    # Append through the relationship (not just book_id) so a detail read in
    # this same session sees the new draft immediately, not a stale collection.
    book.editions.append(clone)
    session.flush()

    change_log.append(
        session,
        "edition_cloned",
        actor_id=actor_id,
        book_id=source.book_id,
        edition_id=clone.id,
        payload={
            "source_edition_id": source_id,
            "edition_number": next_number,
            "slug": clone_slug,
        },
    )
    # Relation context is part of the clone; set_supersedes enforces the
    # acyclic rule and writes its own log row.
    set_supersedes(session, clone, source, actor_id=actor_id)
    return clone


def update_book(
    session: Session,
    book: Book,
    *,
    title_ar: str,
    title_fr: str | None = None,
    description: str | None = None,
    category: Category | None = None,
    authors: Iterable[Author] = (),
    attribution_kind: AttributionKind | str = AttributionKind.PUBLISHED_BY,
    attribution_name: str | None = None,
    legal_role: LegalRole | str = LegalRole.DOCTRINE,
    actor_id: int | None = None,
) -> Book:
    """Edit the work's catalog fields in place (Story 2.3).

    Validation runs before any assignment, so a rejected save leaves the
    session exactly as it was — including no log row. Only fields that truly
    changed are named in the flat ``book_updated`` payload.
    """
    book_id = _require_persisted(book)

    title = title_ar.strip()
    if not title:
        raise CatalogError(
            "أدخل عنوان الكتاب بالعربية.",
            code="title_required",
            field="title_ar",
        )
    if len(title) > 300:
        raise CatalogError(
            "عنوان الكتاب طويل جدًا. اختصره إلى 300 حرف أو أقل.",
            code="title_too_long",
            field="title_ar",
        )

    french = title_fr.strip() if title_fr and title_fr.strip() else None
    if french is not None and len(french) > 300:
        raise CatalogError(
            "العنوان الفرنسي طويل جدًا. اختصره إلى 300 حرف أو أقل.",
            code="title_fr_too_long",
            field="title_fr",
        )

    try:
        kind = AttributionKind(attribution_kind)
    except ValueError as exc:
        raise CatalogError(
            "جهة النشر غير معروفة. اختر: صدر عن دار الأفق، نُشر لجهة، أو نشر مشترك.",
            code="attribution_kind_invalid",
            field="attribution_kind",
        ) from exc
    _validate_attribution(kind, attribution_name, field="attribution_name")
    name = attribution_name.strip() if attribution_name else None
    if name is not None and len(name) > 200:
        raise CatalogError(
            "اسم الجهة طويل جدًا. اختصره إلى 200 حرف أو أقل.",
            code="attribution_name_too_long",
            field="attribution_name",
        )

    try:
        role = LegalRole(legal_role)
    except ValueError as exc:
        raise CatalogError(
            "الدور القانوني غير معروف. اختر: القانون، شرح، أو مؤلف فقهي.",
            code="legal_role_invalid",
            field="legal_role",
        ) from exc

    body = description.strip() if description and description.strip() else None
    author_list = list(authors)
    author_ids = [author.id for author in author_list]

    changed: list[str] = []
    if book.title_ar != title:
        book.title_ar = title
        changed.append("title_ar")
    if book.title_fr != french:
        book.title_fr = french
        changed.append("title_fr")
    if book.description != body:
        book.description = body
        changed.append("description")
    if book.category_id != (category.id if category else None):
        book.category_id = category.id if category else None
        changed.append("category_id")
    if [author.id for author in book.authors] != author_ids:
        book.authors = author_list
        changed.append("author_ids")
    if AttributionKind(book.attribution_kind) != kind:
        book.attribution_kind = kind
        changed.append("attribution_kind")
    if book.attribution_name != name:
        book.attribution_name = name
        changed.append("attribution_name")
    if LegalRole(book.legal_role) != role:
        book.legal_role = role
        changed.append("legal_role")

    if not changed:
        return book

    session.flush()
    change_log.append(
        session,
        "book_updated",
        actor_id=actor_id,
        book_id=book_id,
        payload={"fields": ",".join(changed)},
    )
    return book


def update_edition(
    session: Session,
    edition: Edition,
    *,
    edition_number: int,
    price_centimes: int,
    print_date: date | None = None,
    stock_state: StockState | str = StockState.UNKNOWN,
    isbn: str | None = None,
    page_count: int | None = None,
    width_mm: int | None = None,
    height_mm: int | None = None,
    actor_id: int | None = None,
) -> Edition:
    """Edit one printing's facts (Story 2.3), logging only what changed.

    Stock goes through :func:`set_stock_state` so the one honest transition
    path (and its ``stock_changed`` row) is never bypassed by a form save.
    """
    edition_id = _require_persisted(edition)

    if isinstance(edition_number, bool) or not isinstance(edition_number, int):
        raise CatalogError(
            "رقم الطبعة يجب أن يكون رقمًا صحيحًا.",
            code="edition_number_invalid",
            field="edition_number",
        )
    if edition_number < 1:
        raise CatalogError(
            "رقم الطبعة يجب أن يكون 1 أو أكثر. أدخل رقم الطبعة الصحيح.",
            code="edition_number_invalid",
            field="edition_number",
        )

    _validate_price(price_centimes, field="price_centimes")

    if page_count is not None and (
        isinstance(page_count, bool) or not isinstance(page_count, int) or page_count <= 0
    ):
        raise CatalogError(
            "عدد الصفحات يجب أن يكون رقمًا أكبر من صفر.",
            code="page_count_invalid",
            field="page_count",
        )
    for label, value, field, code in (
        ("العرض", width_mm, "width_mm", "width_invalid"),
        ("الارتفاع", height_mm, "height_mm", "height_invalid"),
    ):
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, int) or value <= 0
        ):
            raise CatalogError(
                f"{label} يجب أن يكون رقمًا أكبر من صفر.",
                code=code,
                field=field,
            )

    clean_isbn = isbn.strip() if isbn and isbn.strip() else None
    if clean_isbn is not None and len(clean_isbn) > 20:
        raise CatalogError(
            "رقم ISBN طويل جدًا. تحقّق من الرقم وأعد إدخاله.",
            code="isbn_too_long",
            field="isbn",
        )

    if print_date is not None and not isinstance(print_date, date):
        raise CatalogError(
            "تاريخ الطباعة غير صالح. اختر تاريخًا صحيحًا.",
            code="print_date_invalid",
            field="print_date",
        )

    try:
        new_stock = StockState(stock_state)
    except ValueError as exc:
        raise CatalogError(
            "حالة المخزون غير معروفة. اختر: متوفر، متوفر طلبًا، نفدت، أو غير محدّث.",
            code="stock_state_invalid",
            field="stock_state",
        ) from exc

    if edition.is_published and new_stock == StockState.UNKNOWN:
        raise CatalogError(
            "الطبعة منشورة للزوار، لذا يجب أن تكون حالتها: متوفر، متوفر طلبًا، أو نفدت.",
            code="published_stock_unknown",
            field="stock_state",
        )

    changed: list[str] = []
    if edition.edition_number != edition_number:
        edition.edition_number = edition_number
        changed.append("edition_number")
    if edition.price_centimes != price_centimes:
        edition.price_centimes = price_centimes
        changed.append("price_centimes")
    if edition.print_date != print_date:
        edition.print_date = print_date
        changed.append("print_date")
    if edition.isbn != clean_isbn:
        edition.isbn = clean_isbn
        changed.append("isbn")
    if edition.page_count != page_count:
        edition.page_count = page_count
        changed.append("page_count")
    if edition.width_mm != width_mm:
        edition.width_mm = width_mm
        changed.append("width_mm")
    if edition.height_mm != height_mm:
        edition.height_mm = height_mm
        changed.append("height_mm")

    # Runs before the other fields are flushed so an invalid stock rejection
    # leaves no partial edition_updated row in the transaction.
    set_stock_state(session, edition, new_stock, actor_id=actor_id)

    if not changed:
        return edition

    session.flush()
    change_log.append(
        session,
        "edition_updated",
        actor_id=actor_id,
        book_id=edition.book_id,
        edition_id=edition_id,
        payload={"fields": ",".join(changed)},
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
    if kind not in _MEDIA_COLUMNS:
        raise CatalogError(
            "هذا النوع من الوسائط لا يُربط بالطبعة.",
            code="media_kind_not_edition_asset",
        )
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
    # The neutral draft state is not an honest public claim (FR-12). Staff must
    # confirm the stock before the edition can appear on the catalog.
    if StockState(edition.stock_state) == StockState.UNKNOWN:
        raise CatalogError(
            "حدّد حالة المخزون قبل النشر: متوفر، متوفر طلبًا، أو نفدت.",
            code="publish_stock_unknown",
            field="stock_state",
        )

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


def publish_and_activate(
    session: Session, edition: Edition, *, actor_id: int | None = None
) -> Edition:
    """Publish an edition and move the public "current" truth when it should.

    A clone is published after its predecessor: when the edition it supersedes
    is the current public edition, publishing activates the clone and the
    predecessor becomes non-current. The old page then renders its archive
    badge plus the one-tap successor link (Story 1.6) — never the reverse
    direction (FR-8/FR-9).
    """
    publish_edition(session, edition, actor_id=actor_id)

    current = session.scalar(
        select(Edition).where(
            Edition.book_id == edition.book_id,
            Edition.is_current.is_(True),
            Edition.is_published.is_(True),
        )
    )
    if current is None or edition.supersedes_edition_id == current.id:
        set_current_edition(session, edition, actor_id=actor_id)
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
