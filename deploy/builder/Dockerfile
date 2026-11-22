# Story 1.5 — the event-triggered catalog builder.
#
# The image carries the public site's source and dependencies; it does not
# carry a prerendered catalog, because the catalog only exists in the live
# database. On start it runs `react-router build` against `/api/internal/*`
# and re-runs it after each debounced catalog event.
FROM node:24-bookworm-slim

ENV PNPM_HOME=/pnpm \
    PATH="/pnpm:$PATH" \
    DALFK_BUILDER_REPO_ROOT=/repo \
    DALFK_INTERNAL_API_URL=http://app:8000 \
    DALFK_WEB_STATIC_ROOT=/srv/web-static \
    DALFK_BUILDER_POLL_SECONDS=10 \
    DALFK_BUILDER_DEBOUNCE_SECONDS=20 \
    DALFK_BUILDER_MAX_WAIT_SECONDS=120 \
    DALFK_BUILDER_INGEST_DEFER_SECONDS=900 \
    DALFK_BUILDER_BUILD_TIMEOUT_SECONDS=900

# The 2 GB droplet's memory budget: cap the Node heap so a rebuild can never
# trigger the OOM killer that would take the single writer down.
ENV NODE_OPTIONS=--max-old-space-size=448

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
COPY deploy/builder ./builder

CMD ["node", "/repo/builder/builder.mjs"]
