"""Media ingest jobs — the durable state of the watermarking pipeline (Story 1.3).

The row is the job's whole observable life: queued, processing, done or failed
with a retry count. Two disciplines make it safe on the single SQLite writer:

* **One writer.** The runner process is the only thing that changes ``status``
  and the audit fields; CPU-bound pool workers return plain results and never
  touch a session.
* **Restart-safe.** A job left in ``processing`` by a crash is requeued by
  :func:`app.services.media.jobs.recover_interrupted_jobs`; processing is
  idempotent because assets are content-hash-named and written atomically.

Nothing here is append-only: a job row is *state*, while its history lives in
``change_log`` (``media_ingested`` / ``media_ingest_failed``).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.models.base import TimestampMixin
from app.models.enums import IngestStatus, MediaKind, enum_values


class IngestJob(TimestampMixin, Base):
    __tablename__ = "ingest_jobs"
    __table_args__ = (
        CheckConstraint("attempts >= 0", name="attempts_non_negative"),
        CheckConstraint("max_attempts >= 1", name="max_attempts_positive"),
        CheckConstraint("source_size_bytes > 0", name="source_size_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # SET NULL keeps the audit row when an edition is deleted; the job's
    # result payload still carries the paths it wrote.
    edition_id: Mapped[int | None] = mapped_column(
        ForeignKey("editions.id", ondelete="SET NULL"), index=True
    )

    # Story 1.14: an author portrait is a distinct target. Exactly one of
    # edition_id / author_id is set for a job.
    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("authors.id", ondelete="SET NULL"), index=True
    )

    # Story 1.17: a site-owned brand asset has no catalog target; its stable
    # key (``about-books``) names the destination row in ``site_assets``.
    site_asset_key: Mapped[str | None] = mapped_column(String(60), index=True)

    media_kind: Mapped[MediaKind] = mapped_column(
        Enum(
            MediaKind,
            name="media_kind",
            native_enum=False,
            length=24,
            create_constraint=True,
            values_callable=lambda enum: enum_values(enum),
            validate_strings=True,
        ),
        nullable=False,
    )

    status: Mapped[IngestStatus] = mapped_column(
        Enum(
            IngestStatus,
            name="ingest_status",
            native_enum=False,
            length=16,
            create_constraint=True,
            values_callable=lambda enum: enum_values(enum),
            validate_strings=True,
        ),
        nullable=False,
        default=IngestStatus.PENDING,
        server_default=IngestStatus.PENDING.value,
        index=True,
    )

    # The uploaded source: staged outside the served media volume so an
    # unwatermarked byte is never publicly reachable (DR-1).
    source_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    source_path: Mapped[str | None] = mapped_column(String(500))
    source_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    source_sha256: Mapped[str | None] = mapped_column(String(64))

    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)

    error_code: Mapped[str | None] = mapped_column(String(80))
    error_message_ar: Mapped[str | None] = mapped_column(Text)

    # Result metadata: canonical path, variants list, byte sizes, hash.
    # Internal pipeline output only — never copied into a change_log payload.
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON)

    # NFR-8's per-ingest check: true only when the watermark was re-detected
    # in the stored artifact, not merely applied.
    watermark_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="0"
    )

    # Named staff accounts arrive in Story 2.1; NULL means system/migration.
    actor_id: Mapped[int | None] = mapped_column(Integer, index=True)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def can_retry(self) -> bool:
        return self.status is IngestStatus.FAILED and self.attempts < self.max_attempts
