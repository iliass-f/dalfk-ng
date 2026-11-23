# syntax=docker/dockerfile:1

# ---- Stage 1: build both frontends -----------------------------------------
FROM node:24-bookworm-slim AS frontend

ENV PNPM_HOME=/pnpm
ENV PATH="$PNPM_HOME:$PATH"

WORKDIR /repo

RUN corepack enable && corepack prepare pnpm@10.20.0 --activate

# Install from the lockfile first so dependency layers cache across source edits.
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml .npmrc ./
COPY apps/web/package.json apps/web/package.json
COPY apps/admin/package.json apps/admin/package.json
COPY packages/ui/package.json packages/ui/package.json
RUN pnpm install --frozen-lockfile

COPY apps ./apps
COPY packages ./packages
# The image build runs WITHOUT a live API, so the web build must not attempt
# to prerender (prerenderPaths() fetches /api/internal/sitemap). The builder
# container performs the real prerender against the live DB at deploy time —
# architecture decision #1; the builder image's own comment says the same.
ENV DALFK_SKIP_PRERENDER=1
RUN pnpm --filter web build && pnpm --filter admin build

# ---- Stage 2: Python API runtime -------------------------------------------
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim AS runtime

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

WORKDIR /app/server

# Ghostscript is a hard dependency of the summary-PDF leg (Story 1.3): it runs
# the ebook-preset downsampling pass that keeps served summaries near 5 MB.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ghostscript \
    && rm -rf /var/lib/apt/lists/*

COPY server/pyproject.toml server/uv.lock server/README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY server/app ./app
COPY server/migration ./migration
COPY server/alembic.ini ./
COPY server/alembic ./alembic

# Frontend artefacts: Caddy serves /srv/web-static; FastAPI mounts /admin.
COPY --from=frontend /repo/apps/web/build/client /srv/web-static
COPY --from=frontend /repo/apps/admin/dist /srv/admin

ENV DALFK_WEB_STATIC_ROOT=/srv/web-static \
    DALFK_ADMIN_ROOT=/srv/admin

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
