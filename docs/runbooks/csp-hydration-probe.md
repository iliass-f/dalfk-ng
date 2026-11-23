# CSP & hydration probe (Story 1.12)

The public site only hydrates when Caddy's CSP allows React Router's inline
hydration scripts. The static-volume Playwright gates cannot see proxy headers,
so this probe runs against the real Compose stack (Caddy + app + builder).

## Run it

```bash
# 1. Boot the prod-like stack and let the builder finish its first prerender.
docker compose -f deploy/compose.dev.yaml up --build -d

# 2. Seed a catalog (skip if the volume already holds the migrated catalog).
docker compose -f deploy/compose.dev.yaml exec -T app \
  uv run --no-sync python -m app.seed
# Seed-only deployments also need a jacket for the overlay check:
docker compose -f deploy/compose.dev.yaml exec -T app \
  uv run --no-sync python -m app.seed_demo_media

# 3. Probe through Caddy (internal CA → ignoreHTTPSErrors in the script).
DALFK_PROBE_BASE_URL=https://localhost:8443 \
DALFK_PROBE_EVIDENCE=/tmp/csp-hydration-probe.json \
pnpm --filter web probe:hydration
```

Optional admin sign-in (a TOTP helper account; never the owner's password):

```bash
DALFK_PROBE_ADMIN_NAME=probe-helper DALFK_PROBE_ADMIN_CODE=123456 \
DALFK_PROBE_BASE_URL=https://localhost:8443 pnpm --filter web probe:hydration
```

## What must be true

- `/search/?q=القانون` renders book-result links (> 0) after hydration.
- The header menu disclosure opens and focus lands in the search field.
- A book page's JacketPairViewer opens, advances to the back cover, and the
  image loads.
- `/admin/login` loads under the same policy; with credentials, sign-in
  reaches `/admin/books`.
- Zero `securitypolicyviolation` events and zero CSP console errors.

## Recorded evidence

**2026-11-23**, `https://localhost:8443`, migrated catalog (2,100 books):

```
search-results: 48 book links
header-menu:    open, focused
jacket-viewer:  /books/legacy-830, back cover loaded
admin:          loaded, signed in (probe-helper)
cspViolations:  0
```

Regression proof: restoring `script-src 'self'` in the Caddyfile makes the
probe exit 1 with `Executing inline script violates … 'script-src 'self''`.
Story 1.13 wires the same probe into the blocking compose-smoke CI job.
