# Dar Al Afak — dalfk-ng

The new Dar Al Afak catalog: a prerendered public site, a staff admin SPA, and
a FastAPI/SQLite server — one pnpm workspace plus one uv project.

## Layout

```
apps/web        React Router v7 public site (ssr:false, prerendered)
apps/admin      Vite + React admin SPA (served at /admin/)
packages/ui     Tailwind v4 tokens and shared components
server          FastAPI app, Alembic migrations, pytest suite
deploy          Compose dev stack, Caddyfile, multi-stage Dockerfile, builder
```

## Prerequisites

- Node 20.19+ or 22.12+ (CI uses Node 24) and pnpm 10 (`corepack enable`)
- Python 3.13 and [uv](https://docs.astral.sh/uv/) 0.13+
- Docker Compose (only for the prod-like local stack)

## First run

```bash
pnpm install
uv sync --directory server
cp .env.example .env          # then set DALFK_SECRET_KEY
uv run --directory server uvicorn app.main:app --reload
pnpm --filter web dev         # http://localhost:5173
pnpm --filter admin dev       # http://localhost:5174/admin/
```

`DALFK_DATABASE_URL` and `DALFK_SECRET_KEY` are required: the server exits with
a validation error rather than starting half-configured.

## Checks

```bash
pnpm lint
pnpm typecheck
pnpm test
pnpm build
uv run --directory server ruff check .
uv run --directory server pyright
uv run --directory server pytest
```

CI runs exactly this chain plus a multi-stage Docker build.

## Local prod-like stack

```bash
docker compose -f deploy/compose.dev.yaml up --build
# https://localhost:8443 — local TLS certificate from Caddy's internal CA
```

The builder is the only writer of the `web-static` volume: it runs the
prerender immediately, then reruns the debounced React Router build after each
catalog event, reading the live DB through the read-only `/api/internal/*` API.
Security headers and `X-Robots-Tag: noindex` on `/api` and `/admin` are declared
once in `deploy/Caddyfile` and asserted by
`server/tests/test_deploy_contract.py`.

## Decisions on the record

- `docs/decisions/0001-browser-floor-mechanism.md` — the NFR-15 runtime floor
  mechanism.
