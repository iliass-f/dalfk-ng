"""Closed vocabularies shared by the catalog and the log substrate.

Values are stored as lowercase strings (``available``, ``published_by``) so the
database, the API payloads and the TypeScript types all speak the same
``snake_case`` dialect — no enum-name translation layer.
"""

from enum import StrEnum


class StockState(StrEnum):
    """FR-12's three honest states plus the neutral draft state (Story 2.4).

    The UX names the three truth states «متوفر» / «متوفر طلبًا» / «نفدت» —
    available, on order, out of print. ``unknown`` is the neutral state a fresh
    clone carries until a staff member confirms the new printing's stock; it is
    never presented publicly as one of the three honest states.
    """

    AVAILABLE = "available"
    ON_ORDER = "on_order"
    OUT_OF_PRINT = "out_of_print"
    UNKNOWN = "unknown"


class AttributionKind(StrEnum):
    """Whether we published the work or distribute it for someone else."""

    PUBLISHED_BY = "published_by"
    DISTRIBUTED_FOR = "distributed_for"
    CO_PUBLISHED = "co_published"


class LegalRole(StrEnum):
    """The legal-structure facet search groups by (FR-6).

    ``code`` is the law itself, ``commentary`` a شرح/تعليق on a code, and
    ``doctrine`` related scholarly works. The vocabulary is deliberately small
    and Arabic-labelled in the UI, never a generic tag cloud.
    """

    CODE = "code"
    COMMENTARY = "commentary"
    DOCTRINE = "doctrine"


class ActorKind(StrEnum):
    """Who wrote a change-log row before named staff accounts exist."""

    SYSTEM = "system"
    STAFF = "staff"


class OrderSource(StrEnum):
    """Where an order came from (FR-19): web, WhatsApp or phone."""

    WEB = "web"
    WHATSAPP = "whatsapp"
    PHONE = "phone"


class OrderState(StrEnum):
    """The ledger's operational states (Story 5.2 uses all of them).

    ``new`` is the only state a fresh order carries. The rest advance with one
    tap each; ``cancelled`` requires a reason (Story 5.2). Persisted as lowercase
    values so the API, SPA and database speak one dialect.
    """

    NEW = "new"
    CONTACTED = "contacted"
    PREPARED = "prepared"
    DONE = "done"
    CANCELLED = "cancelled"
    STAFF = "staff"


class MediaKind(StrEnum):
    """The assets the ingest pipeline owns (Stories 1.3, 1.14 and 1.17).

    Cover/summary values map to columns on
    :class:`app.models.catalog.Edition`; ``AUTHOR_PHOTO`` maps to
    ``Author.photo_path``; ``BRAND_PHOTO`` maps to a :class:`SiteAsset` row
    (the About page's books photo). Portraits and brand photos are the kinds
    that skip the seal watermark — neither is a published scan. No other module
    names a destination path (the pipeline is the only writer of the media
    volume).
    """

    COVER_FRONT = "cover_front"
    COVER_BACK = "cover_back"
    SUMMARY = "summary"
    AUTHOR_PHOTO = "author_photo"
    BRAND_PHOTO = "brand_photo"


class JobStatus(StrEnum):
    """Lifecycle of a generic background job (Story 2.7's email queue).

    The media pipeline keeps its own ``ingest_jobs`` table for its stricter
    one-writer contract; ``jobs`` carries the notification leg (owner recovery
    now, the R2 parrot email later) through one retry-safe queue.
    """

    PENDING = "pending"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


class IngestStatus(StrEnum):
    """Lifecycle of one ``ingest_jobs`` row.

    Only the runner process writes these values; pool workers return results.
    ``processing`` is deliberately recoverable: on restart the runner requeues
    it, so an interrupted job never stays stuck.
    """

    PENDING = "pending"
    PROCESSING = "processing"
    DONE = "done"
    FAILED = "failed"


def enum_values(enum_cls: type[StrEnum]) -> list[str]:
    """Persist the enum *values*, not the member names (SQLAlchemy hook)."""
    return [member.value for member in enum_cls]
