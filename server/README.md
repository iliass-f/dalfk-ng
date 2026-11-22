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
