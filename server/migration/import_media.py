"""Legacy media migration through the Epic-1 ingest pipeline (Story 3.2).

Every legacy cover and summary is validated, watermarked, versioned and stored
by the **same** pipeline the Scanner Bridge uses — no parallel route (FR-15,
DR-1). This module only finds the legacy files and calls
``media_jobs.ingest_media``; the stored artifact is the pipeline's output.

Dry-run is the default. ``--apply`` requires the Story 3.1 catalog import to
have run first (editions are found by their deterministic ``legacy-<id>`` slug);
every asset is accounted for in the report, and the run ends with a full (100 %)
watermark audit and the median summary size for NFR-8/SC-5 evidence.

The legacy dump has no separate media table: the asset fields on ``books_book``
(front_image, back_image, summary) are the legacy media record. Report counts
reconcile against exactly those references.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.config import Settings
from app.models.catalog import Edition
from app.models.enums import IngestStatus, MediaKind
from app.services.media import audit as media_audit
from app.services.media import jobs as media_jobs
from app.services.media import storage
from app.services.media.errors import MediaError
from sqlalchemy import select
from sqlalchemy.orm import Session

from migration.import_legacy import edition_slug, parse_dump

ASSET_FIELDS: tuple[tuple[MediaKind, str, str], ...] = (
    (MediaKind.COVER_FRONT, "front_image", "cover_front_path"),
    (MediaKind.COVER_BACK, "back_image", "cover_back_path"),
    (MediaKind.SUMMARY, "summary", "summary_path"),
)
SUMMARY_MEDIAN_LIMIT = 5 * 1024 * 1024


@dataclass(frozen=True)
class MediaCandidate:
    legacy_id: int
    edition_slug: str
    kind: MediaKind
    source_field: str
    relative_path: str
    path: Path | None
    unprocessable_reason: str | None = None


@dataclass(frozen=True)
class SkippedAsset:
    legacy_id: int
    kind: str
    path: str
    reason: str


@dataclass
class MediaImportReport:
    dump: str
    legacy_media: str
    dry_run: bool
    limited_to: int | None = None
    source_counts: dict[str, int] = field(default_factory=dict)
    migrated: dict[str, int] = field(default_factory=dict)
    already_present: dict[str, int] = field(default_factory=dict)
    skipped: list[SkippedAsset] = field(default_factory=list)
    reconciliation: dict[str, dict[str, Any]] = field(default_factory=dict)
    nfr8: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "dump": self.dump,
            "legacyMedia": self.legacy_media,
            "dryRun": self.dry_run,
            "limitedTo": self.limited_to,
            "sourceCounts": self.source_counts,
            "migrated": self.migrated,
            "alreadyPresent": self.already_present,
            "skipped": [
                {
                    "legacyId": item.legacy_id,
                    "kind": item.kind,
                    "path": item.path,
                    "reason": item.reason,
                }
                for item in self.skipped
            ],
            "skippedCount": len(self.skipped),
            "reconciliation": self.reconciliation,
            "nfr8": self.nfr8,
        }


def _kind_name(kind: MediaKind) -> str:
    return {
        MediaKind.COVER_FRONT: "front",
        MediaKind.COVER_BACK: "back",
        MediaKind.SUMMARY: "summary",
    }[kind]


def _safe_legacy_path(root: Path, relative: str) -> tuple[Path | None, str | None]:
    cleaned = relative.replace("\\", "/").strip().lstrip("/")
    if not cleaned:
        return None, "empty media path"
    candidate = (root / cleaned).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None, "path escapes the legacy media root"
    return candidate, None


def _candidates(
    dump: Path | str, legacy_media: Path | str
) -> tuple[list[MediaCandidate], dict[str, int]]:
    root = Path(legacy_media).resolve()
    tables = parse_dump(dump)
    candidates: list[MediaCandidate] = []
    counts = {"books": 0, "front": 0, "back": 0, "summary": 0}

    for row in sorted(
        tables.get("books_book", []), key=lambda item: int(item.get("id") or 0)
    ):
        legacy_id = int(row.get("id") or 0)
        if legacy_id <= 0:
            continue
        counts["books"] += 1
        title = (row.get("title") or "").strip()
        slug = edition_slug(legacy_id, title)
        for kind, source_field, _column in ASSET_FIELDS:
            raw = (row.get(source_field) or "").strip()
            if not raw:
                continue
            counts[_kind_name(kind)] += 1
            path, reason = _safe_legacy_path(root, raw)
            if path is not None and not path.is_file():
                reason = "source media file is missing"
            elif (
                path is not None
                and kind is MediaKind.SUMMARY
                and path.suffix.lower() != ".pdf"
            ):
                reason = "summary scan is not a PDF"
            candidates.append(
                MediaCandidate(
                    legacy_id=legacy_id,
                    edition_slug=slug,
                    kind=kind,
                    source_field=source_field,
                    relative_path=raw,
                    path=path,
                    unprocessable_reason=reason,
                )
            )
    return candidates, counts


def _reconcile(
    report: MediaImportReport, counts: dict[str, int]
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for name in ("front", "back", "summary"):
        source = counts[name]
        migrated = report.migrated.get(name, 0)
        existing = report.already_present.get(name, 0)
        skipped = sum(1 for item in report.skipped if item.kind == name)
        result[name] = {
            "source": source,
            "migrated": migrated,
            "alreadyPresent": existing,
            "skipped": skipped,
            "ok": source == migrated + existing + skipped,
        }
    return result


def run_media_import(
    dump: Path | str,
    legacy_media: Path | str,
    *,
    session: Session | None = None,
    settings: Settings | None = None,
    dry_run: bool = True,
    limit: int | None = None,
    run_audit: bool = True,
) -> MediaImportReport:
    """Account for every legacy asset and, when applying, ingest it once."""
    if not dry_run and (session is None or settings is None):
        raise ValueError("an apply run requires a database session and settings")

    candidates, counts = _candidates(dump, legacy_media)
    report = MediaImportReport(
        dump=str(dump),
        legacy_media=str(legacy_media),
        dry_run=dry_run,
        limited_to=limit,
        source_counts=counts,
    )

    processed = 0
    editions: dict[str, Edition | None] = {}
    summary_sizes: list[int] = []
    watermark_verified = 0

    for candidate in candidates:
        if limit is not None and processed >= limit:
            break
        processed += 1
        kind_name = _kind_name(candidate.kind)

        if candidate.unprocessable_reason is not None:
            report.skipped.append(
                SkippedAsset(
                    candidate.legacy_id,
                    kind_name,
                    candidate.relative_path,
                    candidate.unprocessable_reason,
                )
            )
            continue

        if dry_run:
            report.migrated[kind_name] = report.migrated.get(kind_name, 0) + 1
            continue

        assert session is not None and settings is not None
        if candidate.edition_slug not in editions:
            editions[candidate.edition_slug] = session.scalar(
                select(Edition).where(Edition.slug == candidate.edition_slug)
            )
        edition = editions[candidate.edition_slug]
        if edition is None:
            report.skipped.append(
                SkippedAsset(
                    candidate.legacy_id,
                    kind_name,
                    candidate.relative_path,
                    "edition not imported (run the catalog import first)",
                )
            )
            continue

        column = next(
            column
            for kind, _field, column in ASSET_FIELDS
            if kind is candidate.kind
        )
        if getattr(edition, column):
            report.already_present[kind_name] = (
                report.already_present.get(kind_name, 0) + 1
            )
            continue

        try:
            assert candidate.path is not None
            data = candidate.path.read_bytes()
            job = media_jobs.ingest_media(
                session,
                edition=edition,
                media_kind=candidate.kind,
                filename=candidate.path.name,
                data=data,
                settings=settings,
            )
        except MediaError as exc:
            report.skipped.append(
                SkippedAsset(
                    candidate.legacy_id,
                    kind_name,
                    candidate.relative_path,
                    f"{exc.code}: {exc.cause_ar} {exc.next_step_ar}",
                )
            )
            continue
        except OSError as exc:
            report.skipped.append(
                SkippedAsset(
                    candidate.legacy_id,
                    kind_name,
                    candidate.relative_path,
                    f"could not read the legacy file: {exc}",
                )
            )
            continue

        if job.status is not IngestStatus.DONE:
            report.skipped.append(
                SkippedAsset(
                    candidate.legacy_id,
                    kind_name,
                    candidate.relative_path,
                    job.error_message_ar or "the ingest pipeline rejected the asset",
                )
            )
            continue

        report.migrated[kind_name] = report.migrated.get(kind_name, 0) + 1
        if job.watermark_verified:
            watermark_verified += 1
        if candidate.kind is MediaKind.SUMMARY and edition.summary_path:
            try:
                stored = storage.absolute_path(settings.media_root, edition.summary_path)
                summary_sizes.append(stored.stat().st_size)
            except (OSError, ValueError):
                pass

    report.reconciliation = _reconcile(report, counts)

    if dry_run:
        report.nfr8 = {
            "watermarksVerified": None,
            "summaryCount": report.migrated.get("summary", 0),
            "summaryMedianBytes": None,
            "summaryMedianOk": None,
            "audit": None,
            "note": "dry run — nothing ingested or audited",
        }
        return report

    assert session is not None and settings is not None
    audit_payload: dict[str, Any] | None = None
    if run_audit:
        audit_report = media_audit.run_audit(
            session,
            media_root=settings.media_root,
            sample_percent=100,
            commit=False,
        )
        audit_payload = {
            "publishedAssets": audit_report.published_assets,
            "checked": audit_report.checked,
            "passed": audit_report.passed,
            "missing": audit_report.missing_count,
        }
        session.flush()

    median = int(statistics.median(summary_sizes)) if summary_sizes else None
    report.nfr8 = {
        "watermarksVerified": watermark_verified,
        "summaryCount": len(summary_sizes),
        "summaryMedianBytes": median,
        "summaryMedianOk": median is None or median <= SUMMARY_MEDIAN_LIMIT,
        "audit": audit_payload,
    }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Migrate legacy covers and summaries through the ingest pipeline."
    )
    parser.add_argument("--dump", required=True, type=Path)
    parser.add_argument(
        "--legacy-media",
        required=True,
        type=Path,
        help="root directory containing the legacy photos/ and summaries/ folders",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="ingest into the database/media volume (default: dry run)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="process at most N assets (rehearsal); omit for the full set",
    )
    parser.add_argument("--report", type=Path)
    parser.add_argument(
        "--no-audit",
        action="store_true",
        help="skip the post-apply 100% watermark audit",
    )
    args = parser.parse_args(argv)

    if args.apply:
        from app.config import get_settings
        from app.db import session_scope

        settings = get_settings()
        with session_scope() as session:
            report = run_media_import(
                args.dump,
                args.legacy_media,
                session=session,
                settings=settings,
                dry_run=False,
                limit=args.limit,
                run_audit=not args.no_audit,
            )
    else:
        report = run_media_import(
            args.dump,
            args.legacy_media,
            dry_run=True,
            limit=args.limit,
        )

    payload = json.dumps(report.to_dict(), ensure_ascii=False, indent=2)
    if args.report:
        args.report.write_text(payload + "\n", encoding="utf-8")
    else:
        sys.stdout.write(payload + "\n")

    reconciled = all(item["ok"] for item in report.reconciliation.values())
    median_ok = report.nfr8.get("summaryMedianOk") in (None, True)
    audit_ok = (
        report.nfr8.get("audit") is None
        or int(report.nfr8["audit"].get("missing", 0)) == 0
    )
    return 0 if reconciled and median_ok and audit_ok else 1


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
