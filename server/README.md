# dalfk-ng server

FastAPI + SQLAlchemy + Alembic application. Run from this directory (or via
`uv run --directory server ...` from the repo root):

```bash
uv sync
uv run uvicorn app.main:app --reload
uv run pytest
uv run ruff check .
uv run pyright
```

`DALFK_DATABASE_URL` and `DALFK_SECRET_KEY` are required; see `../.env.example`.

## Database and fixtures

Alembic is the only schema mutator. The naming convention (plural snake_case
tables, `<singular>_id` foreign keys, `ix_<table>_<column>` indexes) lives in
`app/db.py` and is owned by one `MetaData`; models never hand-name constraints.

```bash
uv run alembic upgrade head                 # apply migrations
uv run python -m app.seed                   # idempotent development catalog
```

`app.seed` loads 35 books across the twelve legal categories, mixed
Arabic/French titles, edition chains with successor relations, and all three
stock states. It is safe to re-run: natural keys are looked up first, so a
second run changes nothing (and writes no new change-log rows).

Every catalog mutation goes through `app/services/catalog.py`, which appends a
past-tense `change_log` row in the same transaction. Seed/automation rows carry
`actor_id = NULL` and `actor_kind = 'system'` until named staff accounts land
(Story 2.1). The log and `analytics_events` are append-only — the ORM rejects
updates and deletes.

## Media ingest (Story 1.3)

`app/services/media/` is the **only writer of the served media volume**. Uploads
are validated by magic bytes, staged outside the media root
(`DALFK_INGEST_STAGING_ROOT`), queued in `ingest_jobs`, and processed by the
in-process runner (or a `ProcessPoolExecutor`). Pool workers return results; the
runner alone changes job status and attaches the asset URL to an edition.

* Images: JPEG/PNG/WebP ≤ 15 MB → Pillow strips metadata → 360/640/1024 WebP
  variants + a 1200px JPEG for WhatsApp unfurls → seal watermark → stored as
  `books/{book_id}/cover-front.{hash}.webp` (hash is the cache-buster).
* PDFs: ≤ 50 MB → pikepdf parse check → Ghostscript `/ebook` downsample when
  `gs` is present (the runtime image installs it) → seal on every page →
  linearize → `books/{book_id}/summary.{hash}.pdf`.
* Every stored asset is re-checked for the watermark before the job reports
  `done`; a failed check stores nothing. Each ingest and each failure writes a
  flat `change_log` row.
* Startup requeues jobs left in `processing`; `jobs.retry_job` retries a failed
  job while its staged source remains and attempts are left.
* The monthly 5% audit (`services/media/audit.py`) is scheduled by APScheduler
  at 03:30 Africa/Casablanca on day 1 and logs `media_audit_completed` plus one
  `media_check_failed` per missing mark for the admin status surface.

Development without Ghostscript still works: summaries are stamped and stored,
with `ghostscript_note: ghostscript_missing` recorded on the job.

