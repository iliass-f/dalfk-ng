"""Read-only listing queries behind ``/api/internal`` (Story 1.5).

The event-triggered builder renders every public page at build time, so this
module is the **single implementation** of each catalog read (architecture
law: one query language — Python — and no TS-side SQL). Nothing here writes:
the internal router is a read-only window onto the live database for the
compose-network builder.

Public listing rules:

* only **published, current** editions appear (a superseded edition keeps its
  archive page, never a catalog card);
* the neutral ``unknown`` stock state is never shown — it is a draft state,
  not one of the three honest public states (FR-12);
* ordering is stable (category order, Arabic title, edition id) so pagination
  never shuffles between requests.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from math import ceil
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.config import get_settings
from app.models.catalog import Author, Book, Category, Edition, book_authors
from app.models.change_log import ChangeLog
from app.models.enums import AttributionKind, StockState
from app.models.site import SiteAsset
from app.services import description as description_service
from app.services.media import jobs as media_jobs
from app.services.media import storage as media_storage

PER_PAGE = 24
WHATSNEW_WINDOW_DAYS = 30
WHATSNEW_LIMIT = 12
WHATSNEW_EVENTS = ("edition_published", "stock_changed")

# URL vocabulary ⇄ stored enum. Hyphenated slugs are what the public site
# links; the database keeps snake_case like every other enum value.
STOCK_FILTERS: dict[str, StockState] = {
    "available": StockState.AVAILABLE,
    "on-order": StockState.ON_ORDER,
    "out-of-print": StockState.OUT_OF_PRINT,
}
STOCK_SLUGS: dict[StockState, str] = {state: slug for slug, state in STOCK_FILTERS.items()}


class ListingError(ValueError):
    """A listing request that cannot be served (unknown slug, bad page)."""


def parse_stock(value: str | None) -> StockState | None:
    if value is None or value == "":
        return None
    try:
        return STOCK_FILTERS[value]
    except KeyError as exc:
        raise ListingError(
            f"unknown stock filter {value!r}; expected one of {sorted(STOCK_FILTERS)}"
        ) from exc


def _public_conditions() -> list[Any]:
    return [
        Edition.is_published.is_(True),
        Edition.is_current.is_(True),
        Edition.stock_state != StockState.UNKNOWN,
    ]


def _base_statement(
    *,
    category_slug: str | None = None,
    author_slug: str | None = None,
) -> Select[Edition]:
    """The one public-edition query every listing and count derives from."""
    stmt = (
        select(Edition)
        .join(Edition.book)
        .join(Book.category, isouter=True)
        .where(*_public_conditions())
    )
    if category_slug is not None:
        stmt = stmt.where(Category.slug == category_slug)
    if author_slug is not None:
        stmt = stmt.join(Book.authors).where(Author.slug == author_slug)
    return stmt


def _count(
    session: Session,
    *,
    stock: StockState | None = None,
    category_slug: str | None = None,
    author_slug: str | None = None,
) -> int:
    stmt = _base_statement(category_slug=category_slug, author_slug=author_slug)
    if stock is not None:
        stmt = stmt.where(Edition.stock_state == stock)
    stmt = stmt.with_only_columns(func.count(Edition.id)).order_by(None)
    return int(session.scalar(stmt) or 0)


def total_pages(total_items: int, per_page: int = PER_PAGE) -> int:
    return max(1, ceil(total_items / per_page))


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _variant_or_canonical(relative: str, width: int) -> str:
    """Prefer the ``.w{width}`` sibling when it exists on disk.

    The ingest pipeline writes breakpoint variants only for sources at least
    as wide as the breakpoint (a 209px legacy scan is stored as its own
    primary — never upscaled), so a blindly derived sibling URL can 404.
    Falling back to the canonical asset keeps every card and page image live;
    a stat per image is nothing next to serving the bytes.
    """
    variant = media_storage.variant_relative_path(relative, width)
    try:
        if media_storage.absolute_path(get_settings().media_root, variant).exists():
            return variant
    except (OSError, ValueError):
        pass
    return relative


def _cover_url(edition: Edition, *, width: int = 360) -> str | None:
    if not edition.cover_front_path:
        return None
    try:
        relative = media_storage.url_to_relative(edition.cover_front_path)
        return media_storage.public_url(_variant_or_canonical(relative, width))
    except ValueError:
        # A corrupt path must never break a build; fall back to the original
        # asset exactly as stored (still a versioned media URL).
        return edition.cover_front_path


def _media_url(path: str | None, *, width: int | None = None) -> str | None:
    """A public media URL from a stored edition path, width-variant aware."""
    if not path:
        return None
    try:
        relative = media_storage.url_to_relative(path)
        if width is not None:
            relative = _variant_or_canonical(relative, width)
        return media_storage.public_url(relative)
    except ValueError:
        return path


def _og_image_url(edition: Edition) -> str | None:
    """The 1200px JPEG sibling WhatsApp unfurls (Story 1.8).

    The pipeline stores it beside the primary WebP under the same hash, so the
    URL is derived from the stored cover path — never a hand-built filename.
    """
    if not edition.cover_front_path:
        return None
    try:
        relative = media_storage.url_to_relative(edition.cover_front_path)
    except ValueError:
        return None
    stem, dot, extension = relative.rpartition(".")
    if not dot or extension.lower() not in {"webp", "jpg", "jpeg", "png"}:
        return None
    return media_storage.public_url(f"{stem}.jpg")


def _jacket_shots(edition: Edition) -> list[dict[str, str]]:
    """The inspectable jacket images, front first.

    The schema stores a front/back pair today; the viewer treats the list as
    open-ended so extra shots can be added without changing its contract. A
    missing image simply drops out of the list — the cover tap is not rendered
    when there is nothing to inspect.
    """
    shots: list[dict[str, str]] = []
    front = _cover_url(edition, width=1024)
    if front:
        shots.append({"kind": "front", "url": front})
    back = _media_url(edition.cover_back_path, width=1024)
    if back:
        shots.append({"kind": "back", "url": back})
    return shots


def _successor_edition(edition: Edition) -> Edition | None:
    """The published edition that directly supersedes this one (Story 1.6)."""
    successors = [
        candidate
        for candidate in edition.superseded_by
        if candidate.is_published and candidate.id != edition.id
    ]
    if not successors:
        return None
    return max(successors, key=lambda candidate: candidate.edition_number)


def _successor_url(edition: Edition) -> str | None:
    successor = _successor_edition(edition)
    return None if successor is None else f"/books/{successor.slug}"


def _book_card(edition: Edition) -> dict[str, Any]:
    book = edition.book
    authors = book.authors
    author_line = "، ".join(author.name_ar for author in authors) if authors else ""

    # Every published edition of the work, newest first. Author pages render
    # this strip beneath each card so a work's edition history is one tap away
    # (Story 1.8); catalog grids ignore it.
    editions = [
        {
            "slug": candidate.slug,
            "url": f"/books/{candidate.slug}",
            "editionNumber": candidate.edition_number,
            "isCurrent": bool(candidate.is_current),
            "printYear": candidate.print_date.year if candidate.print_date else None,
        }
        for candidate in sorted(
            (e for e in book.editions if e.is_published),
            key=lambda e: e.edition_number,
            reverse=True,
        )
    ]

    return {
        "slug": edition.slug,
        "url": f"/books/{edition.slug}",
        "titleAr": book.title_ar,
        "titleFr": book.title_fr,
        "authorLine": author_line,
        "authors": [
            {"slug": author.slug, "nameAr": author.name_ar, "nameFr": author.name_fr}
            for author in authors
        ],
        "category": (
            {"slug": book.category.slug, "nameAr": book.category.name_ar}
            if book.category is not None
            else None
        ),
        "coverUrl": _cover_url(edition),
        "priceCentimes": edition.price_centimes,
        "stockState": STOCK_SLUGS[StockState(edition.stock_state)],
        "editionNumber": edition.edition_number,
        "successorUrl": _successor_url(edition),
        "editions": editions,
    }


def book_cards_by_id(
    session: Session, book_ids: list[int] | set[int]
) -> dict[int, dict[str, Any]]:
    """Current-edition cards keyed by book id (search's result renderer).

    One query for every match, so grouping 50 hits never becomes 50 reads. A
    book without a public current edition simply has no card and drops out.
    """
    if not book_ids:
        return {}
    stmt = (
        select(Edition)
        .where(Edition.book_id.in_(book_ids), *_public_conditions())
        .options(
            joinedload(Edition.book).joinedload(Book.category),
            joinedload(Edition.book).selectinload(Book.authors),
            joinedload(Edition.book).selectinload(Book.editions),
            selectinload(Edition.superseded_by),
        )
    )
    return {
        edition.book_id: _book_card(edition)
        for edition in session.scalars(stmt).unique().all()
    }


# The Edition Passport's four states (Story 1.6 / FR-8). The names are the
# component's vocabulary, not the database's, so the page never re-derives
# edition truth from flags.
PASSPORT_CURRENT = "current"
PASSPORT_SUPERSEDED = "superseded"
PASSPORT_UNLINKED = "unlinked"


def _passport_state(edition: Edition, successor: Edition | None) -> str:
    """Decide edition currency exactly once, in Python (no TS-side truth)."""
    if edition.is_current:
        # The current edition always carries the seal badge, whatever its
        # stock state; the stock chip is the only place «نفدت» is stated.
        return PASSPORT_CURRENT
    if successor is not None:
        return PASSPORT_SUPERSEDED
    # Non-current with a missing successor relation: archive line, no anchor.
    return PASSPORT_UNLINKED


def _archive_year(edition: Edition, successor: Edition | None) -> int | None:
    """The year the law stood as this edition states it.

    The archive line belongs to non-current editions only (FR-8). The
    colophon's print year is the honest anchor; a missing print date falls
    back to the successor's year so the line never invents one.
    """
    if edition.is_current:
        return None
    if edition.print_date is not None:
        return edition.print_date.year
    if successor is not None and successor.print_date is not None:
        return successor.print_date.year
    return None


def _book_detail(edition: Edition) -> dict[str, Any]:
    """The nine-field FR-2 answer plus the Edition Passport record.

    The public page is an *edition* page: a superseded edition keeps its own
    URL, marked non-current, with one working successor link (FR-8).
    """
    book = edition.book
    authors = book.authors
    successor = _successor_edition(edition)
    stock_state = StockState(edition.stock_state)
    safe_description = description_service.sanitize_description(book.description)

    return {
        "slug": edition.slug,
        "url": f"/books/{edition.slug}",
        "canonicalPath": f"/books/{edition.slug}",
        "titleAr": book.title_ar,
        "titleFr": book.title_fr,
        "descriptionHtml": safe_description,
        "descriptionExcerpt": description_service.plain_text_excerpt(safe_description),
        "authorLine": "، ".join(author.name_ar for author in authors) if authors else "",
        "authors": [
            {"slug": author.slug, "nameAr": author.name_ar, "nameFr": author.name_fr}
            for author in authors
        ],
        "category": (
            {"slug": book.category.slug, "nameAr": book.category.name_ar}
            if book.category is not None
            else None
        ),
        # 640px covers the 2× rendering of the book page's largest cover.
        "coverUrl": _cover_url(edition, width=640),
        "coverBackUrl": _media_url(edition.cover_back_path, width=640),
        "ogImageUrl": _og_image_url(edition),
        "jacketShots": _jacket_shots(edition),
        "summaryUrl": _media_url(edition.summary_path),
        "priceCentimes": edition.price_centimes,
        "stockState": STOCK_SLUGS.get(stock_state, "unknown"),
        "editionNumber": edition.edition_number,
        "printDate": edition.print_date.isoformat() if edition.print_date else None,
        "printYear": edition.print_date.year if edition.print_date else None,
        "pageCount": edition.page_count,
        "isbn": edition.isbn,
        "dimensions": {
            "widthMm": edition.width_mm,
            "heightMm": edition.height_mm,
        },
        "attributionKind": AttributionKind(book.attribution_kind).value,
        "attributionName": book.attribution_name,
        "isCurrent": bool(edition.is_current),
        "passportState": _passport_state(edition, successor),
        "archiveYear": _archive_year(edition, successor),
        "successor": (
            {
                "slug": successor.slug,
                "url": f"/books/{successor.slug}",
                "editionNumber": successor.edition_number,
            }
            if successor is not None
            else None
        ),
    }


def book_detail(session: Session, slug: str) -> dict[str, Any] | None:
    """One public edition page, keyed by its canonical slug.

    Published is the only gate: a superseded edition is still public (its
    archive URL must keep working), while a draft is invisible. The load is
    eager so the builder makes one query per page, not an N+1.
    """
    edition = session.scalar(
        select(Edition)
        .where(Edition.slug == slug, Edition.is_published.is_(True))
        .options(
            joinedload(Edition.book).joinedload(Book.category),
            joinedload(Edition.book).selectinload(Book.authors),
            selectinload(Edition.superseded_by),
        )
    )
    if edition is None:
        return None
    return _book_detail(edition)



def _stock_counts(
    session: Session, *, category_slug: str | None = None, author_slug: str | None = None
) -> dict[str, int]:
    stmt = (
        _base_statement(category_slug=category_slug, author_slug=author_slug)
        .with_only_columns(Edition.stock_state, func.count(Edition.id))
        .group_by(Edition.stock_state)
        .order_by(None)
    )
    counts = {slug: 0 for slug in STOCK_FILTERS}
    for state, count in session.execute(stmt).all():
        slug = STOCK_SLUGS.get(StockState(state))
        if slug is not None:
            counts[slug] = int(count)
    return counts


def listing_page(
    session: Session,
    *,
    page: int = 1,
    stock: str | None = None,
    category_slug: str | None = None,
    author_slug: str | None = None,
    per_page: int = PER_PAGE,
) -> dict[str, Any]:
    """One page of public cards, with the filter counts the page UI needs."""
    state = parse_stock(stock)
    requested_page = max(1, int(page))

    total_items = _count(
        session, stock=state, category_slug=category_slug, author_slug=author_slug
    )
    pages = total_pages(total_items, per_page)

    stmt = _base_statement(category_slug=category_slug, author_slug=author_slug)
    if state is not None:
        stmt = stmt.where(Edition.stock_state == state)

    stmt = (
        stmt.options(
            joinedload(Edition.book).joinedload(Book.category),
            joinedload(Edition.book).selectinload(Book.authors),
            joinedload(Edition.book).selectinload(Book.editions),
            selectinload(Edition.superseded_by),
        )
        .order_by(Category.sort_order, Book.title_ar, Edition.id)
        .limit(per_page)
        .offset((requested_page - 1) * per_page)
    )
    editions = session.scalars(stmt).unique().all()

    return {
        "generatedAt": _now(),
        "page": requested_page,
        "perPage": per_page,
        "totalItems": total_items,
        "totalPages": pages,
        "stockFilter": STOCK_SLUGS[state] if state is not None else None,
        "stockCounts": _stock_counts(
            session, category_slug=category_slug, author_slug=author_slug
        ),
        "items": [_book_card(edition) for edition in editions],
    }


def _public_edition_counts_by_category(session: Session) -> dict[int, int]:
    stmt = (
        select(Book.category_id, func.count(Edition.id))
        .join(Edition, Edition.book_id == Book.id)
        .where(*_public_conditions())
        .group_by(Book.category_id)
    )
    return {
        int(category_id): int(count)
        for category_id, count in session.execute(stmt).all()
        if category_id is not None
    }


def category_index(session: Session) -> list[dict[str, Any]]:
    counts = _public_edition_counts_by_category(session)
    categories = session.scalars(
        select(Category).order_by(Category.sort_order, Category.name_ar)
    ).all()
    return [
        {
            "slug": category.slug,
            "nameAr": category.name_ar,
            "nameFr": category.name_fr,
            "bookCount": counts.get(category.id, 0),
        }
        for category in categories
    ]


def category_detail(session: Session, slug: str) -> dict[str, Any] | None:
    category = session.scalar(select(Category).where(Category.slug == slug))
    if category is None:
        return None
    counts = _public_edition_counts_by_category(session)
    return {
        "slug": category.slug,
        "nameAr": category.name_ar,
        "nameFr": category.name_fr,
        "bookCount": counts.get(category.id, 0),
    }


def _public_edition_counts_by_author(session: Session) -> dict[int, int]:
    stmt = (
        select(book_authors.c.author_id, func.count(Edition.id))
        .join(Book, Book.id == book_authors.c.book_id)
        .join(Edition, Edition.book_id == Book.id)
        .where(*_public_conditions())
        .group_by(book_authors.c.author_id)
    )
    return {
        int(author_id): int(count) for author_id, count in session.execute(stmt).all()
    }


def author_index(session: Session) -> list[dict[str, Any]]:
    counts = _public_edition_counts_by_author(session)
    authors = session.scalars(select(Author).order_by(Author.name_ar)).all()
    return [
        {
            "slug": author.slug,
            "nameAr": author.name_ar,
            "nameFr": author.name_fr,
            "bio": author.bio,
            "photoUrl": author.photo_path,
            "bookCount": counts.get(author.id, 0),
        }
        for author in authors
    ]


def _author_og_image(author: Author) -> str | None:
    """The first published work's cover JPEG, for the author share card."""
    candidates = sorted(
        (
            edition
            for book in author.books
            for edition in book.editions
            if edition.is_published and edition.cover_front_path
        ),
        key=lambda edition: edition.id or 0,
    )
    for edition in candidates:
        image = _og_image_url(edition)
        if image is not None:
            return image
    return None


def author_detail(session: Session, slug: str) -> dict[str, Any] | None:
    author = session.scalar(
        select(Author)
        .where(Author.slug == slug)
        .options(selectinload(Author.books).selectinload(Book.editions))
    )
    if author is None:
        return None
    counts = _public_edition_counts_by_author(session)
    return {
        "slug": author.slug,
        "nameAr": author.name_ar,
        "nameFr": author.name_fr,
        "bio": author.bio,
        # Sanitize on read too: rows written before Story 1.14 may still carry
        # legacy markup. The public page renders `.book-description` HTML.
        "bioHtml": description_service.sanitize_description(author.bio),
        "bioExcerpt": description_service.plain_text_excerpt(author.bio),
        "photoUrl": _media_url(author.photo_path, width=360),
        "ogImageUrl": _author_og_image(author),
        "bookCount": counts.get(author.id, 0),
    }


def site_asset(session: Session, key: str) -> dict[str, Any] | None:
    """One site-owned pipeline asset for a prerendered page (Story 1.17).

    Only a verified row is served: an unverified store would be a broken image
    and a broken trust surface. The path is the hash-versioned URL from the
    ingest runner — never assembled here.
    """
    asset = session.get(SiteAsset, key)
    if asset is None or not asset.verified:
        return None
    return {
        "key": asset.key,
        "url": asset.path,
        "ogUrl": _jpeg_sibling(asset.path),
        "width": asset.width,
        "height": asset.height,
        "verified": asset.verified,
    }


def _jpeg_sibling(url: str) -> str | None:
    """The pipeline's WhatsApp-safe JPEG sibling of a stored WebP (Story 1.8)."""
    relative = media_storage.url_to_relative(url)
    stem, dot, extension = relative.rpartition(".")
    if not dot or extension.lower() != "webp":
        return None
    return media_storage.public_url(f"{stem}.jpg")


def _page_paths(base: str, pages: int) -> list[str]:
    return [base if page == 1 else f"{base}/page/{page}" for page in range(1, pages + 1)]


def sitemap_paths(session: Session, *, with_views: bool = False) -> dict[str, Any]:
    """Every canonical public URL, plus (optionally) the builder's prerender set.

    Stock-filtered views are deliberately absent from the canonical list: they
    canonicalise to the unfiltered listing (a filter is a view, not a page),
    so listing them would advertise duplicates to Google. They are still real
    pages the filter chips link to, so ``with_views`` adds them under
    ``prerender`` — a superset the builder must emit as static files, while
    the XML sitemap keeps listing only canonical URLs.
    """
    paths: list[str] = []

    # The search shell is prerendered; the query runs at runtime through
    # /api/search. Results are shareable via ?q= and the page is crawlable.
    paths.append("/search")
    # The Gulf welcome mat (Story 5.8) — a real page international buyers
    # land on; canonical, sitemap-listed and contact taps are counted.
    paths.append("/pages/gulf")
    # The company's own trust surface (Story 1.17). The legacy URL survives
    # the cutover without a redirect, so it is canonical and sitemap-listed.
    paths.append("/about")
    paths.extend(_page_paths("/catalog", total_pages(_count(session))))
    paths.append("/categories")

    for category in category_index(session):
        category_total = _count(session, category_slug=category["slug"])
        paths.extend(
            _page_paths(
                f"/categories/{category['slug']}",
                total_pages(category_total),
            )
        )

    paths.append("/authors")
    # Every author in the catalog has a canonical page, even before their
    # first work is published (FR-5); the page's honest empty state serves it.
    for author in author_index(session):
        author_total = _count(session, author_slug=author["slug"])
        paths.extend(
            _page_paths(
                f"/authors/{author['slug']}",
                total_pages(author_total),
            )
        )

    # Every published edition has its own canonical page — current editions
    # and the superseded archive alike (FR-8). Drafts never enter the sitemap,
    # so the builder never prerenders an unpublished slug.
    book_slugs = session.scalars(
        select(Edition.slug)
        .where(Edition.is_published.is_(True))
        .order_by(Edition.id)
    ).all()
    paths.extend(f"/books/{slug}" for slug in book_slugs)

    payload = {
        "generatedAt": _now(),
        "paths": ["/", *paths, "/sitemap.xml", "/robots.txt"],
    }
    if with_views:
        # /checkout is a real page the cart links to, but it is transactional:
        # it must be prerendered and must never appear in the XML sitemap.
        payload["prerender"] = [
            *payload["paths"],
            "/checkout",
            *_stock_view_paths(session),
        ]
    return payload


def _stock_view_paths(session: Session) -> list[str]:
    """The stock-filter views linked from every listing's filter chips.

    These are servable pages (the URL grammar and the chips exist since
    Story 1.5), never sitemap entries: each canonicalises to its unfiltered
    listing. Omitting them from the prerender list left Caddy's file_server
    answering 404 to the site's own links.
    """
    views: list[str] = []
    for stock in STOCK_FILTERS:
        views.append(f"/catalog/stock/{stock}")
    for category in category_index(session):
        for stock in STOCK_FILTERS:
            views.append(f"/categories/{category['slug']}/stock/{stock}")
    return views


def rebuild_state(session: Session) -> dict[str, Any]:
    """The builder's polling contract: has the catalog changed, and may I run?

    ``ingestActive`` is true while a media job is pending or processing; the
    builder defers its CPU-heavy Node build until the watermarking pipeline is
    idle on the 2 GB droplet (architecture's memory-budget rule).
    """
    latest = session.scalar(select(ChangeLog).order_by(ChangeLog.id.desc()).limit(1))
    return {
        "revision": str(latest.id) if latest is not None else "0",
        "latestChangeAt": _iso_utc(latest.occurred_at) if latest is not None else None,
        "ingestActive": media_jobs.has_active_jobs(session),
    }


def _aware(value: datetime) -> datetime:
    """SQLite round-trips naive timestamps; interpret them as UTC."""
    if value.tzinfo is not None:
        return value
    return datetime.combine(value.date(), value.time(), tzinfo=UTC)


def whats_new(
    session: Session,
    *,
    window_days: int = WHATSNEW_WINDOW_DAYS,
    limit: int = WHATSNEW_LIMIT,
) -> dict[str, Any]:
    """The dated new-editions/restocks shelf (FR-32, Story 1.10).

    Qualifying history is ``edition_published`` plus ``stock_changed`` whose
    payload says ``available``. A book appears once — its newest qualifying
    event — and always renders its *current* public edition, so the stock chip
    is today's honest state, not the state on the event date. The window is 30
    days; older rows are excluded rather than back-filled.
    """
    cutoff = datetime.now(UTC) - timedelta(days=window_days)
    rows = session.scalars(
        select(ChangeLog)
        .where(ChangeLog.event.in_(WHATSNEW_EVENTS))
        .order_by(ChangeLog.occurred_at.desc(), ChangeLog.id.desc())
        .limit(500)
    ).all()

    picked: list[ChangeLog] = []
    seen: set[int] = set()
    for row in rows:
        if _aware(row.occurred_at) < cutoff:
            continue
        if row.book_id is None or row.book_id in seen:
            continue
        if row.event == "stock_changed" and row.payload.get("to") != "available":
            continue
        seen.add(row.book_id)
        picked.append(row)
        if len(picked) >= limit:
            break

    cards = book_cards_by_id(session, seen)
    entries = []
    for row in picked:
        card = cards.get(row.book_id) if row.book_id is not None else None
        if card is None:
            continue
        entries.append(
            {
                "date": _iso_utc(row.occurred_at),
                "kind": (
                    "new-edition" if row.event == "edition_published" else "restock"
                ),
                "book": card,
            }
        )

    return {
        "generatedAt": _now(),
        "windowDays": window_days,
        "entries": entries,
    }


def _iso_utc(value: datetime) -> str:
    """SQLite round-trips naive timestamps; include the UTC offset on the wire."""
    iso = value.isoformat()
    return iso if value.tzinfo is not None else f"{iso}+00:00"
