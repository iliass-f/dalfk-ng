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
