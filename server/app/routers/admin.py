"""Session-gated admin API (Stories 2.2–2.3).

Every route here depends on the signed-session check from Story 2.1, so an
expired or missing cookie answers 401 with an Arabic plain-language message.
The admin SPA treats that as "go to the login route", never as a stack trace.

Writes carry the acting account into ``change_log`` (Story 2.1's attribution
spine) and are atomic: a rejected form save rolls the whole transaction back,
so a book cannot be half-edited when its edition fails validation.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db import session_scope_for
from app.models.catalog import Author, Book, Category, Edition
from app.models.enums import MediaKind
from app.models.order import Order
from app.models.staff import StaffAccount
from app.routers.auth import current_staff
from app.services import admin_catalog, catalog, customer_data, staff
from app.services import backup as backup_service
from app.services import freeze as freeze_service
from app.services import orders as orders_service
from app.services import stats as stats_service
from app.services.catalog import CatalogError
from app.services.media import errors as media_errors
from app.services.media import jobs as media_jobs
from app.services.media import validation as media_validation
from app.services.media.errors import MediaError
from app.services.staff import StaffError

router = APIRouter(prefix="/admin", tags=["admin"])

# FastAPI's Annotated form keeps the dependency out of a default value, which
# is both the framework's modern style and lint-clean.
CurrentStaff = Annotated[StaffAccount, Depends(current_staff)]


def require_manager(account: CurrentStaff) -> StaffAccount:
    """The single gate for account management: the ``can_manage_users`` flag.

    There is no roles table and no permission tree; a non-flagged helper gets
    an Arabic 403 and the SPA never renders the surface for them.
    """
    if not account.can_manage_users:
        raise HTTPException(
            status_code=403,
            detail="إدارة الحسابات متاحة للمديرين فقط.",
        )
    return account


Manager = Annotated[StaffAccount, Depends(require_manager)]


def require_not_frozen(request: Request) -> None:
    """The cutover sentinel: writes are refused while the freeze file exists."""
    state = freeze_service.status(request.app.state.settings)
    if state["frozen"]:
        raise HTTPException(
            status_code=423,
            detail=(
                "الإدارة مجمّدة مؤقتًا لأعمال الترحيل. "
                "يُعاد فتحها فور انتهاء العملية."
            ),
        )


FrozenGate = Annotated[None, Depends(require_not_frozen)]


class EditionUpdateBody(BaseModel):
    edition_number: int
    price_centimes: int
    print_date: date | None = None
    stock_state: str
    isbn: str | None = None
    page_count: int | None = None
    width_mm: int | None = None
    height_mm: int | None = None


class AccountCreateBody(BaseModel):
    account_name: str


class OrderQuickAddBody(BaseModel):
    title: str
    quantity: int = 1
    unit_price_centimes: int = 0
    phone: str
    city: str | None = None
    note: str | None = None
    name: str | None = None
    source: str = "phone"
    book_id: int | None = None
    confirm_duplicate: bool = False


class OrderTransitionBody(BaseModel):
    state: str
    reason: str | None = None


class OrderCustomerBody(BaseModel):
    """Rectification of the four customer fields; no ordering data changes."""

    name: str | None = None
    phone: str | None = None
    city: str | None = None
    note: str | None = None


class BookUpdateBody(BaseModel):
    title_ar: str
    title_fr: str | None = None
    description: str | None = None
    category_id: int | None = None
    author_ids: list[int] = []
    attribution_kind: str
    attribution_name: str | None = None
    legal_role: str
    edition: EditionUpdateBody | None = None


def _catalog_error(exc: CatalogError) -> JSONResponse:
    """The editor's error envelope: Arabic sentence plus the field it marks."""
    return JSONResponse(
        {
            "detail": exc.message_ar,
            "code": exc.code,
            "fields": {exc.field: exc.message_ar} if exc.field else {},
        },
        status_code=400,
    )


def _media_error(exc: MediaError) -> JSONResponse:
    """The pipeline's Arabic cause + next step, verbatim (NFR-10).

    Nothing about the file's internals, a stack trace, or a bare code leaks;
    ``cause_ar`` / ``next_step_ar`` let the Scanner Bridge render two lines.
    """
    return JSONResponse(exc.envelope(), status_code=400)


def _edition_media_payload(session: Session, edition: Edition) -> dict[str, object]:
    """Current watermarked assets plus the edition's recent ingest jobs."""
    return {
        "editionId": edition.id,
        "media": {
            "coverFront": edition.cover_front_path,
            "coverBack": edition.cover_back_path,
            "summary": edition.summary_path,
        },
        "jobs": media_jobs.list_statuses(session, edition_id=edition.id, limit=20),
    }


def _staff_error(exc: StaffError) -> JSONResponse:
    return JSONResponse(
        {
            "detail": exc.message_ar,
            "code": exc.code,
            "fields": {exc.field: exc.message_ar} if exc.field else {},
        },
        status_code=400,
    )


def _account_payload(account: StaffAccount) -> dict[str, object]:
    """The manager screen's roster row — no roles, only the one flag."""
    return {
        "id": account.id,
        "accountName": account.account_name,
        "isActive": bool(account.is_active),
        "canManageUsers": bool(account.can_manage_users),
        "hasTotp": account.totp_secret is not None,
        "lastLoginAt": (
            account.last_login_at.isoformat() if account.last_login_at else None
        ),
    }


def _missing_account() -> HTTPException:
    return HTTPException(
        status_code=404,
        detail="الحساب غير موجود. أعد تحميل الصفحة.",
    )


def _missing_book() -> HTTPException:
    return HTTPException(
        status_code=404,
        detail="الكتاب غير موجود. ربما حُذف؛ عُد إلى قائمة الكتب.",
    )


def _missing_edition() -> HTTPException:
    return HTTPException(
        status_code=404,
        detail="الطبعة غير موجودة. ربما تغيّرت؛ أعد تحميل الصفحة.",
    )


def _load_book(session: Session, book_id: int) -> Book:
    book = session.scalar(
        select(Book)
        .where(Book.id == book_id)
        .options(selectinload(Book.authors), selectinload(Book.editions))
    )
    if book is None:
        raise _missing_book()
    return book


def _latest_edition(book: Book) -> Edition | None:
    """The edition staff are working on: the newest printing, draft included.

    A freshly cloned draft outranks the published current edition until it is
    published, so the editor always opens the copy staff just created. The
    public site still follows the single ``is_current`` flag; this helper is
    admin-only truth and never leaks into a public listing.
    """
    if not book.editions:
        return None
    return max(
        book.editions,
        key=lambda candidate: (candidate.edition_number, bool(candidate.is_current)),
    )


def _resolve_relations(
    session: Session, body: BookUpdateBody
) -> tuple[Category | None, list[Author]]:
    category: Category | None = None
    if body.category_id is not None:
        category = session.get(Category, body.category_id)
        if category is None:
            raise CatalogError(
                "التصنيف المختار غير موجود. اختر تصنيفًا من القائمة.",
                code="category_not_found",
                field="category_id",
            )

    ids = list(dict.fromkeys(body.author_ids))
    authors: list[Author] = []
    if ids:
        found = session.scalars(select(Author).where(Author.id.in_(ids))).all()
        by_id = {author.id: author for author in found}
        if any(author_id not in by_id for author_id in ids):
            raise CatalogError(
                "أحد المؤلفين المختارين لم يعد موجودًا. أعد اختيار المؤلفين.",
                code="author_not_found",
                field="author_ids",
            )
        authors = [by_id[author_id] for author_id in ids]
    return category, authors


@router.get("/stats")
def get_stats(
    request: Request,
    account: CurrentStaff,
) -> JSONResponse:
    """The owner's own numbers: analytics_events + change_log, no tracker."""
    with session_scope_for(request.app.state.settings) as session:
        payload = stats_service.overview(session)
    return JSONResponse(payload)


@router.get("/backup-status")
def get_backup_status(
    request: Request,
    account: CurrentStaff,
) -> JSONResponse:
    """Story 4.3 — the recorded backup/restore results, in one read."""
    del account
    return JSONResponse(backup_service.status_report(request.app.state.settings))


@router.get("/orders")
def list_ledger_orders(
    request: Request,
    account: CurrentStaff,
) -> JSONResponse:
    """Today's orders, newest first — the ledger is the shop's memory."""
    del account
    settings = request.app.state.settings
    with session_scope_for(settings) as session:
        rows = orders_service.list_orders(
            session, since=orders_service.shop_day_start(settings)
        )
        return JSONResponse(
            orders_service.ledger_payload(session, rows, settings=settings)
        )


@router.get("/orders/book-options")
def order_book_options(
    request: Request,
    account: CurrentStaff,
    q: str = Query(default="", max_length=120),
) -> JSONResponse:
    """Search-as-you-type over existing books; free text stays valid."""
    del account
    with session_scope_for(request.app.state.settings) as session:
        return JSONResponse({"items": orders_service.book_options(session, q)})


@router.get("/orders/{order_id}")
def get_ledger_order(
    request: Request,
    order_id: int,
    account: CurrentStaff,
) -> JSONResponse:
    """One order, any state and any day — the packing slip's source."""
    del account
    settings = request.app.state.settings
    with session_scope_for(settings) as session:
        order = session.get(Order, order_id)
        if order is None:
            raise HTTPException(
                status_code=404,
                detail="الطلب غير موجود. أعد تحميل السجل.",
            )
        return JSONResponse(
            orders_service.order_payload(order, settings=settings)
        )


@router.post("/orders/{order_id}/redact")
def redact_order_customer(
    request: Request,
    order_id: int,
    account: CurrentStaff,
    gate: FrozenGate,
) -> JSONResponse:
    """One-action deletion of the customer's identifiers (Story 5.9, NFR-17)."""
    del gate
    settings = request.app.state.settings
    with session_scope_for(settings) as session:
        order = session.get(Order, order_id)
        if order is None:
            raise HTTPException(
                status_code=404,
                detail="الطلب غير موجود. أعد تحميل السجل.",
            )
        customer_data.delete_customer_data(
            session, order, actor_id=account.id
        )
        return JSONResponse(
            orders_service.order_payload(order, settings=settings)
        )


@router.patch("/orders/{order_id}/customer")
def correct_order_customer(
    request: Request,
    order_id: int,
    body: OrderCustomerBody,
    account: CurrentStaff,
    gate: FrozenGate,
) -> JSONResponse:
    """Rectification (and the copy path's source) on the same Order Card."""
    del gate
    settings = request.app.state.settings
    with session_scope_for(settings) as session:
        order = session.get(Order, order_id)
        if order is None:
            raise HTTPException(
                status_code=404,
                detail="الطلب غير موجود. أعد تحميل السجل.",
            )
        try:
            customer_data.correct_customer_data(
                session,
                order,
                name=body.name,
                phone=body.phone,
                city=body.city,
                note=body.note,
                actor_id=account.id,
            )
        except orders_service.OrderError as exc:
            session.rollback()
            return JSONResponse(
                {
                    "detail": exc.message_ar,
                    "code": exc.code,
                    "fields": {exc.field: exc.message_ar} if exc.field else {},
                },
                status_code=400,
            )
        return JSONResponse(
            orders_service.order_payload(order, settings=settings)
        )


@router.post("/orders/quick-add", status_code=201)
def quick_add_order(
    request: Request,
    body: OrderQuickAddBody,
    account: CurrentStaff,
    gate: FrozenGate,
) -> JSONResponse:
    """One row from the ledger: staff-entered WhatsApp/phone order."""
    del gate
    settings = request.app.state.settings
    with session_scope_for(settings) as session:
        try:
            order = orders_service.create_order(
                session,
                title=body.title,
                quantity=body.quantity,
                unit_price_centimes=body.unit_price_centimes,
                phone=body.phone,
                source=body.source,
                city=body.city,
                note=body.note,
                name=body.name,
                book_id=body.book_id,
                actor_id=account.id,
                confirm_duplicate=body.confirm_duplicate,
                duplicate_window_minutes=settings.order_duplicate_window_minutes,
                settings=settings,
            )
        except orders_service.DuplicateOrderError as exc:
            session.rollback()
            existing = session.get(Order, exc.existing_order_id)
            return JSONResponse(
                {
                    "detail": exc.message_ar,
                    "code": exc.code,
                    "fields": {exc.field: exc.message_ar} if exc.field else {},
                    "duplicateOrder": (
                        orders_service.order_payload(existing, settings=settings)
                        if existing is not None
                        else None
                    ),
                },
                status_code=409,
            )
        except orders_service.OrderError as exc:
            session.rollback()
            return JSONResponse(
                {
                    "detail": exc.message_ar,
                    "code": exc.code,
                    "fields": {exc.field: exc.message_ar} if exc.field else {},
                },
                status_code=400,
            )
        return JSONResponse(
            orders_service.order_payload(order, settings=settings), status_code=201
        )


@router.post("/orders/{order_id}/transitions")
def transition_order(
    request: Request,
    order_id: int,
    body: OrderTransitionBody,
    account: CurrentStaff,
    gate: FrozenGate,
) -> JSONResponse:
    """One tap, one state, one timestamp — cancellation needs its reason."""
    del gate
    settings = request.app.state.settings
    with session_scope_for(settings) as session:
        order = session.get(Order, order_id)
        if order is None:
            raise HTTPException(
                status_code=404,
                detail="الطلب غير موجود. أعد تحميل السجل.",
            )
        try:
            orders_service.transition_order(
                session,
                order,
                body.state,
                reason=body.reason,
                actor_id=account.id,
            )
        except orders_service.OrderError as exc:
            session.rollback()
            return JSONResponse(
                {
                    "detail": exc.message_ar,
                    "code": exc.code,
                    "fields": {exc.field: exc.message_ar} if exc.field else {},
                },
                status_code=400,
            )
        return JSONResponse(
            orders_service.order_payload(order, settings=settings)
        )


@router.get("/books")
def list_books(
    request: Request,
    account: CurrentStaff,
    q: str | None = Query(default=None, max_length=admin_catalog.MAX_QUERY_LENGTH),
    page: int = Query(default=1, ge=1),
) -> JSONResponse:
    """The admin catalog list — drafts and neutral stock states included."""
    with session_scope_for(request.app.state.settings) as session:
        payload = admin_catalog.books_page(session, query=q, page=page)
    return JSONResponse(payload)


@router.get("/books/{book_id}")
def get_book(
    request: Request,
    book_id: int,
    account: CurrentStaff,
) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        payload = admin_catalog.book_detail(session, book_id)
    if payload is None:
        raise _missing_book()
    return JSONResponse(payload)


@router.get("/options")
def get_options(
    request: Request,
    account: CurrentStaff,
) -> JSONResponse:
    """Picker options for the editor (autocomplete over existing entities)."""
    with session_scope_for(request.app.state.settings) as session:
        return JSONResponse(admin_catalog.options(session))


@router.put("/books/{book_id}")
def update_book(
    request: Request,
    book_id: int,
    body: BookUpdateBody,
    account: CurrentStaff,
    gate: FrozenGate,
) -> JSONResponse:
    """Save the work and its latest edition as one atomic form submission."""
    with session_scope_for(request.app.state.settings) as session:
        book = _load_book(session, book_id)
        try:
            category, authors = _resolve_relations(session, body)
            catalog.update_book(
                session,
                book,
                title_ar=body.title_ar,
                title_fr=body.title_fr,
                description=body.description,
                category=category,
                authors=authors,
                attribution_kind=body.attribution_kind,
                attribution_name=body.attribution_name,
                legal_role=body.legal_role,
                actor_id=account.id,
            )
            if body.edition is not None:
                edition = _latest_edition(book)
                if edition is None:
                    raise CatalogError(
                        "لا توجد طبعة لهذا الكتاب بعد. أنشئ طبعة قبل حفظ بيانات الطبع.",
                        code="edition_missing",
                        field="edition",
                    )
                catalog.update_edition(
                    session,
                    edition,
                    edition_number=body.edition.edition_number,
                    price_centimes=body.edition.price_centimes,
                    print_date=body.edition.print_date,
                    stock_state=body.edition.stock_state,
                    isbn=body.edition.isbn,
                    page_count=body.edition.page_count,
                    width_mm=body.edition.width_mm,
                    height_mm=body.edition.height_mm,
                    actor_id=account.id,
                )
        except CatalogError as exc:
            # Atomic form save: one bad field never half-writes the book.
            session.rollback()
            return _catalog_error(exc)

        payload = admin_catalog.book_detail(session, book_id)
    return JSONResponse(payload)


@router.post("/editions/{edition_id}/publish")
def publish(
    request: Request,
    edition_id: int,
    account: CurrentStaff,
    gate: FrozenGate,
) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        edition = session.get(Edition, edition_id)
        if edition is None:
            raise _missing_edition()
        try:
            catalog.publish_and_activate(session, edition, actor_id=account.id)
        except CatalogError as exc:
            session.rollback()
            return _catalog_error(exc)
        payload = admin_catalog.book_detail(session, edition.book_id)
    return JSONResponse(payload)


@router.post("/editions/{edition_id}/clone")
def clone(
    request: Request,
    edition_id: int,
    account: CurrentStaff,
    gate: FrozenGate,
) -> JSONResponse:
    """Create the next edition as a draft from a published one (FR-9)."""
    with session_scope_for(request.app.state.settings) as session:
        source = session.get(Edition, edition_id)
        if source is None:
            raise _missing_edition()
        try:
            catalog.clone_edition(session, source, actor_id=account.id)
        except CatalogError as exc:
            session.rollback()
            return _catalog_error(exc)
        payload = admin_catalog.book_detail(session, source.book_id)
    return JSONResponse(payload)


@router.post("/editions/{edition_id}/unpublish")
def unpublish(
    request: Request,
    edition_id: int,
    account: CurrentStaff,
    gate: FrozenGate,
) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        edition = session.get(Edition, edition_id)
        if edition is None:
            raise _missing_edition()
        catalog.unpublish_edition(session, edition, actor_id=account.id)
        payload = admin_catalog.book_detail(session, edition.book_id)
    return JSONResponse(payload)


@router.get("/editions/{edition_id}/media")
def get_edition_media(
    request: Request,
    edition_id: int,
    account: CurrentStaff,
) -> JSONResponse:
    """The Scanner Bridge's state: current assets + this edition's jobs."""
    with session_scope_for(request.app.state.settings) as session:
        edition = session.get(Edition, edition_id)
        if edition is None:
            raise _missing_edition()
        return JSONResponse(_edition_media_payload(session, edition))


@router.post("/editions/{edition_id}/media/{media_kind}", status_code=202)
async def upload_edition_media(
    request: Request,
    edition_id: int,
    media_kind: str,
    file: Annotated[UploadFile, File()],
    account: CurrentStaff,
    gate: FrozenGate,
) -> JSONResponse:
    """Accept one jacket image or the summary scan into ``ingest_jobs``.

    The pipeline validates the bytes by content (never filename/MIME), stages
    them outside the served volume, and the background runner watermarks them;
    this route only enqueues. A rejected file stores nothing and answers with
    the Arabic cause + next step.
    """
    try:
        kind = MediaKind(media_kind)
    except ValueError:
        return JSONResponse(
            {
                "detail": "نوع الأصل غير معروف. اختر غلافًا أماميًا أو خلفيًا أو ملخّصًا.",
                "code": "media_kind_invalid",
            },
            status_code=400,
        )

    # Read one byte past the limit: an oversized body is rejected without
    # pulling the whole upload into memory (NFR-10's size gate).
    limit = (
        media_validation.MAX_PDF_BYTES
        if kind is MediaKind.SUMMARY
        else media_validation.MAX_IMAGE_BYTES
    )
    data = await file.read(limit + 1)
    if len(data) > limit:
        return _media_error(
            media_errors.PDF_TOO_LARGE
            if kind is MediaKind.SUMMARY
            else media_errors.IMAGE_TOO_LARGE
        )

    with session_scope_for(request.app.state.settings) as session:
        edition = session.get(Edition, edition_id)
        if edition is None:
            raise _missing_edition()
        try:
            job = media_jobs.submit_ingest_job(
                session,
                edition=edition,
                media_kind=kind,
                filename=file.filename or f"upload-{kind.value}",
                data=data,
                actor_id=account.id,
                settings=request.app.state.settings,
            )
        except MediaError as exc:
            return _media_error(exc)
        except CatalogError as exc:
            return _catalog_error(exc)
        return JSONResponse(media_jobs.job_status(job), status_code=202)


@router.get("/ingest/jobs")
def list_ingest_jobs(
    request: Request,
    account: CurrentStaff,
    edition_id: int | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
) -> JSONResponse:
    """Recent ingest jobs, newest first; optionally scoped to one edition."""
    with session_scope_for(request.app.state.settings) as session:
        return JSONResponse(
            {
                "items": media_jobs.list_statuses(
                    session, edition_id=edition_id, limit=limit
                )
            }
        )


@router.post("/ingest/jobs/{job_id}/retry")
def retry_ingest_job(
    request: Request,
    job_id: int,
    account: CurrentStaff,
    gate: FrozenGate,
) -> JSONResponse:
    """Return a failed job to the queue (the staged source is reused)."""
    with session_scope_for(request.app.state.settings) as session:
        try:
            payload = media_jobs.retry_job_by_id(
                session, job_id, actor_id=account.id
            )
        except MediaError as exc:
            session.rollback()
            return _media_error(exc)
        if payload is None:
            raise HTTPException(
                status_code=404,
                detail="مهمة المعالجة غير موجودة. أعد تحميل الصفحة.",
            )
        return JSONResponse(payload)


@router.get("/freeze-status")
def get_freeze_status(
    request: Request,
    account: CurrentStaff,
) -> JSONResponse:
    del account
    return JSONResponse(freeze_service.status(request.app.state.settings))


@router.get("/accounts")
def list_staff_accounts(
    request: Request,
    manager: Manager,
) -> JSONResponse:
    """The manager roster: every account, its state, and the single flag."""
    del manager
    with session_scope_for(request.app.state.settings) as session:
        accounts = staff.list_accounts(session)
        return JSONResponse({"items": [_account_payload(a) for a in accounts]})


@router.post("/accounts", status_code=201)
def create_staff_account(
    request: Request,
    body: AccountCreateBody,
    manager: Manager,
    gate: FrozenGate,
) -> JSONResponse:
    """Create a TOTP-only helper and return the enrollment QR once."""
    with session_scope_for(request.app.state.settings) as session:
        try:
            account, qr = staff.create_staff_account(
                session,
                body.account_name,
                # The flag is bootstrapped by the owner script; the manager
                # screen creates helpers, never new managers (no RBAC creep).
                can_manage_users=False,
                actor_id=manager.id,
            )
        except StaffError as exc:
            session.rollback()
            return _staff_error(exc)
        return JSONResponse(
            {"account": _account_payload(account), "qr": qr}, status_code=201
        )


@router.post("/accounts/{account_id}/deactivate")
def deactivate_staff_account(
    request: Request,
    account_id: int,
    manager: Manager,
    gate: FrozenGate,
) -> JSONResponse:
    with session_scope_for(request.app.state.settings) as session:
        account = session.get(StaffAccount, account_id)
        if account is None:
            raise _missing_account()
        try:
            staff.deactivate_account(
                session, account, actor_id=manager.id
            )
        except StaffError as exc:
            session.rollback()
            return _staff_error(exc)
        return JSONResponse(_account_payload(account))


@router.post("/accounts/{account_id}/reissue-totp")
def reissue_staff_totp(
    request: Request,
    account_id: int,
    manager: Manager,
    gate: FrozenGate,
) -> JSONResponse:
    """Invalidate the old authenticator secret and show a new QR once."""
    with session_scope_for(request.app.state.settings) as session:
        account = session.get(StaffAccount, account_id)
        if account is None:
            raise _missing_account()
        qr = staff.reissue_totp(session, account, actor_id=manager.id)
        return JSONResponse({"account": _account_payload(account), "qr": qr})
