# Story 1.1: Repository Initialization via the Starter Commands

Status: ready-for-dev

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As a **developer on dalfk-ng**,
I want **the composite scaffold initialized exactly per the architecture's starter commands, with the workspace, tooling floors, and CI skeleton in place**,
So that **every subsequent story builds on the boring, documented foundation the Zero-Nephew future depends on**.

## Acceptance Criteria

1. **Given** a fresh clone of the repository
   **When** the architecture's initialization commands run (`pnpm create react-router@latest apps/web`; `pnpm create vite@latest apps/admin -- --template react-ts`; Tailwind v4 via `@tailwindcss/vite` into `packages/ui`; `uv init --python 3.13 server` with `fastapi[standard]`, `sqlalchemy>=2.1`, alembic, python-multipart, opentelemetry-instrumentation-fastapi, and dev pytest/httpx/ruff)
   **Then** the workspace matches the architecture's tree (`apps/web`, `apps/admin`, `packages/ui`, `server/`, `deploy/`) and both `pnpm install` and `uv sync` succeed

2. **Given** the public site app
   **When** its build configuration is inspected
   **Then** `react-router.config.ts` enables prerender with `ssr:false`, and Vite `build.target` is pinned to RRv7's documented browser floor (Chrome 71 / Safari 12.1 / iOS 12.2) — the Vite default is explicitly overridden, and admin builds inherit the same floor

3. **Given** the server package
   **When** `uv run uvicorn` starts the app factory
   **Then** it serves a health route, loads `pydantic-settings` configuration, and fails fast on missing required settings

4. **Given** `deploy/compose.dev.yaml`
   **When** the local prod-like stack runs
   **Then** app + Caddy + builder start together and serve a placeholder page over local TLS from the checked-in Caddyfile

5. **Given** a push to `main`
   **When** CI runs
   **Then** lint (ruff + oxlint/eslint) → typecheck (tsc + pyright) → unit tests → multi-stage Docker build (Node stage builds both frontends into a slim uv-based runtime) all execute and pass on the skeleton

6. **Given** `.env.example`
   **When** read
   **Then** every compose variable is documented with no secret committed, and the security-header set (HSTS, X-Content-Type-Options, Referrer-Policy, minimal Permissions-Policy, CSP, `X-Robots-Tag: noindex` on `/api` and `/admin`) is asserted by a CI test against the Caddyfile

7. **Given** the NFR-15 browser floor and the pinned Vite build target (which downlevels syntax only — it adds no API polyfills)
   **When** the app runtime's floor mechanism is decided
   **Then** it is named on the record: plugin-legacy-class core-web polyfills for post-ES2018 APIs in the app bundle (the pdf.js leg already carries its own via the 2.16 legacy pin), or the deliberate "prerender-first, interactivity enhanced" stance if the reference-device pass shows the floor holding without them — a decision, not an accident; React 18 is the documented fallback if React 19's runtime floor proves higher

## Tasks / Subtasks

- [ ] **Task 1 — Workspace root & toolchain pins** (AC: 1)
  - [ ] Create root `package.json` (private, `packageManager: "pnpm@<pinned>"`, `engines.node: ">=20.19 <23"`), `pnpm-workspace.yaml` (`apps/*`, `packages/*` — `server/` and `deploy/` are **not** pnpm packages), `.nvmrc` (22.12), `.gitignore`, `.editorconfig`
  - [ ] Add root scripts: `dev:web`, `dev:admin`, `dev:api`, `build`, `lint`, `typecheck`, `test` (each delegating with `pnpm -r --if-present` or `pnpm --filter`)
  - [ ] `.gitignore` must cover `node_modules/`, `.env`, `.venv/`, `__pycache__/`, `data/`, `media/`, `build/`, `dist/`, `*.db*`
  - [ ] Confirm `pnpm install` succeeds at the root with zero nested lockfiles

- [ ] **Task 2 — Public site app (`apps/web`)** (AC: 1, 2, 7)
  - [ ] Scaffold with the ARCH command `pnpm create react-router@latest apps/web`; delete the scaffold's nested lockfile and install from root
  - [ ] **Verify the resolved major**: `react-router` and `@react-router/dev` must be **7.x** (ARCH pins RRv7.18.x). If the create tool now defaults to v8, pin `^7.18` for both and record the deviation in the story's Debug Log
  - [ ] `react-router.config.ts`: `ssr: false`, `prerender: true` (only static routes exist at this stage)
  - [ ] `vite.config.ts`: `build.target = ['chrome71', 'safari12.1', 'ios12.2', 'firefox65', 'edge79']` (comment: overrides Vite's `baseline-widely-available` default; provenance = RRv7 documented floor)
  - [ ] Add the browser-floor mechanism (AC 7) — see *Browser-floor decision* in Dev Notes; wire it in the client entry
  - [ ] Add `@tailwindcss/vite` to the app's dev deps and register the plugin (workspace hoisting is not guaranteed)
  - [ ] Add Vitest + Testing Library + `jsdom`, one smoke test (renders the scaffolded route without throwing), `test` script

- [ ] **Task 3 — Admin app (`apps/admin`)** (AC: 1, 2)
  - [ ] Scaffold with `pnpm create vite@latest apps/admin -- --template react-ts`
  - [ ] `vite.config.ts`: `base: '/admin/'`, `build.target` = the same floor array, dev `server.proxy` for `/api` → `http://localhost:8000`
  - [ ] Add `@tailwindcss/vite` + Vitest smoke test (same shape as web)
  - [ ] Do **not** build the Arabic RTL shell — that is Story 2.2

- [ ] **Task 4 — Design-system package (`packages/ui`)** (AC: 1)
  - [ ] `packages/ui/package.json` **named exactly `ui`** so the ARCH command `pnpm --filter ui add tailwindcss @tailwindcss/vite` works verbatim; `"private": true`, `"type": "module"`, exports `"."` → `src/index.ts` and `"./tokens.css"` → `src/tokens.css`
  - [ ] Run the ARCH command; commit empty `src/index.ts` + `src/tokens.css` (a single `@import "tailwindcss";` placeholder — real `@theme` tokens are Story 1.4)
  - [ ] `apps/web` and `apps/admin` depend on `"ui": "workspace:*"`

- [ ] **Task 5 — Server package (`server/`)** (AC: 1, 3)
  - [ ] `uv init --python 3.13 server`, then from `server/`: `uv add "fastapi[standard]" "sqlalchemy>=2.1" alembic python-multipart pydantic-settings opentelemetry-instrumentation-fastapi` and `uv add --dev pytest httpx ruff pyright`
  - [ ] Remove `uv init`'s template `main.py`; create `app/main.py` (`create_app()` factory), `app/config.py` (`Settings(BaseSettings)` + `get_settings()` with `lru_cache`), `app/routers/health.py`
  - [ ] `create_app()` mounts the health router and returns the app; run target `uvicorn app.main:create_app --factory`
  - [ ] Settings: `app_env` (`development` | `test` | `production`, default `development`), `database_url` (required), `app_secret_key` (required when `app_env == "production"`, otherwise dev default), `static_root`, `media_root`; invalid/missing values raise at import/startup, never at first request
  - [ ] `GET /api/health` → `200 {"status": "ok"}` (no DB dependency yet)
  - [ ] pytest: health route 200 via `httpx.ASGITransport`; settings fail-fast test (monkeypatched env, missing `database_url` → raises); no network, no DB
  - [ ] `pyproject.toml` carries `[tool.ruff]` and `[tool.pyright]` minimal config (line length 100, `target-version = "py313"`, `typeCheckingMode = "basic"`)

- [ ] **Task 6 — `deploy/` production-shaped local stack** (AC: 4, 6)
  - [ ] `deploy/Caddyfile` — one file for dev and prod, site address from `{$SITE_ADDRESS:localhost}` (Caddy's automatic internal CA covers `localhost`; production supplies the real host and gets public TLS)
  - [ ] Routes: `/api/*` → `reverse_proxy app:8000`; `/admin*` → `reverse_proxy app:8000`; everything else → `root * /srv/web-static` + `file_server`
  - [ ] Global `header` block with the full security set (HSTS 1 year + includeSubDomains, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy: camera=(self), microphone=(), geolocation=()`, CSP `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self'; frame-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'`) plus `header /api* X-Robots-Tag "noindex"` and `header /admin* X-Robots-Tag "noindex"`
  - [ ] `deploy/compose.dev.yaml` — `caddy` (ports 80/443), `app` (built from `deploy/Dockerfile`, `env_file: .env`, healthcheck on `/api/health`), `builder` (node:22-alpine placeholder that stays up — `command: ["sleep", "infinity"]`, replaced in Story 1.5); named volumes for `web-static`, `data`, `media`, `caddy_data`, `caddy_config`
  - [ ] `deploy/web-static/index.html` — the placeholder page (Arabic-free is fine; replaced by builder output in Story 1.5)
  - [ ] `deploy/Dockerfile` — multi-stage: Node 22 stage (corepack/pnpm → build `apps/web` + `apps/admin`) → `python:3.13-slim` + uv runtime copying `server/`, web build, admin build; `CMD` runs uvicorn with `--factory`
  - [ ] `.dockerignore` excludes `node_modules`, `.venv`, `data`, `media`, `_bmad*`, `bmalph`, `.ralph`, `old-website-screenshots`
  - [ ] `.env.example` documents every variable referenced by compose/Caddyfile/app (at minimum `SITE_ADDRESS`, `APP_ENV`, `DATABASE_URL`, `APP_SECRET_KEY`, `STATIC_ROOT`, `MEDIA_ROOT`, `ACME_EMAIL`) with placeholder values and **no secrets**
  - [ ] `docker compose -f deploy/compose.dev.yaml up --build` → `https://localhost` serves the placeholder page; `/api/health` returns 200

- [ ] **Task 7 — CI skeleton** (AC: 5, 6)
  - [ ] `.github/workflows/ci.yml`, triggers `push`/`pull_request` to `main`, jobs: `lint` (ruff + eslint), `typecheck` (tsc per app + pyright), `test` (pytest + Vitest), `build` (multi-stage Docker build, `needs: [lint, typecheck, test]`)
  - [ ] Linter decision (settle it, don't carry both): **eslint**, using the RRv7 template's flat config, extended to `apps/admin` and `packages/ui`; ruff for Python. Adding oxlint later is additive and must not duplicate rules
  - [ ] Cache pnpm store and uv cache; Node 22 + pnpm via corepack; Python 3.13 + uv
  - [ ] `server/tests/test_caddyfile_headers.py` — parses `deploy/Caddyfile` text (repo root resolved from `__file__`) and asserts every header in AC 6, including the two `X-Robots-Tag` matchers
  - [ ] `server/tests/test_env_example_parity.py` — every `${VAR}` referenced in `deploy/Caddyfile` and `deploy/compose.dev.yaml` appears in `.env.example`; no value in `.env.example` looks like a real secret
  - [ ] Optional `deploy.yml` is **out of scope** — Story 4.1 owns it

- [ ] **Task 8 — Record the browser-floor decision & document setup** (AC: 7)
  - [ ] `docs/decisions/browser-floor.md`: NFR-15 floor, the pinned `build.target`, the fact that Vite transpiles syntax only, the chosen mechanism (see Dev Notes), the Story 1.11 re-evaluation trigger, and the React 18 fallback
  - [ ] `README.md`: prerequisites (Node 22.12 / pnpm / uv / Docker), `pnpm install`, `cd server && uv sync`, dev commands, compose.dev usage, CI gate list

## Dev Notes

### Scope boundary (do not build ahead)

In scope: scaffold, floors, health route, compose.dev, CI skeleton, env/header assertions, floor decision. **Out of scope and must not appear in this story:** database engine/models/Alembic revisions (1.2), media pipeline (1.3), design tokens/components/fonts/RTL root (1.4), builder + prerendered catalog (1.5), auth (2.1), admin shell (2.2), observability wiring (4.2), `deploy/compose.yaml` production stack (4.1).

### Version pins (ARCH §Starter Template Evaluation, §Core Architectural Decisions)

| Piece | Pin / source of truth |
|---|---|
| Node | 20.19+ or 22.12+ (build/CI only — never on the droplet) |
| React | 19 (React 18 is the documented fallback per AC 7) |
| React Router | v7.18.x, framework mode, `ssr:false` + prerender |
| Vite | whatever `create-react-router` pins; **`build.target` is overridden regardless** |
| Tailwind | v4.3.x via `@tailwindcss/vite`, CSS-first `@theme` (tokens land in 1.4) |
| Python | 3.13, uv-managed |
| FastAPI | 0.165.x (`fastapi[standard]`) |
| SQLAlchemy | 2.1.x (installed now, no models yet) |
| Caddy | 2.11 image |
| pnpm | pinned via `packageManager` (corepack) |

Never introduce, in this story or later: Redis/Celery, JWT, RBAC, ClamAV, CAPTCHA, GraphQL, WebSockets, request-time React SSR, TS-side SQL, CSS-in-JS runtime, a second router library, icon fonts, third-party client trackers. A "temporary" one of these is a review-blocking regression.

### Browser-floor decision (AC 7) — the record

- Vite/esbuild/Oxc **downlevels syntax only**; it injects no API polyfills. The RRv7 floor is the ES2018 + `globalThis` baseline (Chrome 71 / Edge 79 / Safari 12.1 / iOS 12.2 / Firefox 65).
- **Decision taken in this story:** ship a small, explicit **core-web polyfill entry** — `apps/web/app/polyfills.ts`, imported first from `root.tsx` for the client only, `core-js` modules for the specific post-ES2018 APIs the app actually uses, plus a `globalThis` shim for the iOS 12.0–12.1 gap. Start the set at: `globalThis`, `Promise.allSettled`, `Array.prototype.at`, `String.prototype.replaceAll`, `Object.hasOwn` — trim to what the code uses, never `core-js/stable` wholesale.
- Rationale: prerendered HTML alone cannot rescue hydration failures on the median 2016 Android; a named, sized polyfill set is cheaper than a debugged floor. The pdf.js leg is already covered by its own 2.16 legacy pin.
- **Re-evaluation trigger (Story 1.11):** the three-reference-device pass decides whether the polyfill set stays or is replaced by the deliberate "prerender-first, interactivity enhanced" stance. If React 19's runtime floor fails the devices, swap to React 18 inside RRv7 (configuration, not architecture) — record it in `docs/decisions/browser-floor.md` either way.

### Traps that will bite the implementer

1. **`ssr:false` forbids route `headers`/`actions`.** With no runtime server, security headers cannot live in React Router routes. They live in the Caddyfile (proxy of record) — and the CI test asserts the Caddyfile, not a route module. Dev-only direct `:8000` requests will lack them; that is expected.
2. **`ssr:false` without `prerender` is SPA mode** and only renders the root route — loaders on child routes would silently not run. Keep `prerender: true` while every route is static; Story 1.5 turns it into a path list/function.
3. **Pre-rendered output naming:** `build/client/index.html` (plus `__spa-fallback.html` once `/` is prerendered) and `[url].data` navigation payloads. The Dockerfile must copy `apps/web/build/client`, not `dist`.
4. **`pnpm create` writes a nested lockfile** — delete it and install from the root or the workspace will carry two resolutions.
5. **`uv sync` runs inside `server/`.** There is no root Python project; document the cwd in the README so AC 1's "both succeed" is reproducible.
6. **`@tailwindcss/vite` is consumed by each Vite app**, so install it in `apps/web` and `apps/admin` too — the ARCH `--filter ui` command alone does not guarantee resolution under pnpm's isolated linker.
7. **Caddy's internal CA** issues for `localhost` automatically; do not add `tls internal` only for dev, or prod will need a second file. One Caddyfile, `{$SITE_ADDRESS:localhost}`.
8. **Do not let the placeholder builder service crash-loop** — the compose stack must come up clean with `depends_on`/healthchecks, because AC 4 is exercised by hand.
9. **Repo noise:** `_bmad/`, `_bmad-output/`, `bmalph/`, `.ralph/`, `old-website-screenshots/`, `logo_daralafak.png` are not app source. Never add them to the workspace, the Docker context, or the TS project graph.

### Naming & structure rules that already apply

- `snake_case` for JSON/DB/API/storage (a `camelCase` field is review-blocking); TS identifiers stay `camelCase`, Python modules `snake_case`.
- Tables plural `snake_case`; FKs `<singular>_id`; indexes `ix_<table>_<column>` (relevant from 1.2, but the convention belongs in `db.py` when it appears).
- Money as integer centimes; dates ISO 8601 in JSON, UTC in DB.
- The repo tree to create is the one in ARCH §Complete Project Directory Structure — do not invent parallel directories.

### Testing standards

- Python: `pytest` + `httpx` `ASGITransport`, no live server; test files mirror the package (`server/tests/`).
- Frontend: Vitest + Testing Library, `*.test.tsx` beside the subject.
- CI must run exactly what the README documents: `pnpm lint`, `pnpm typecheck`, `pnpm test`, `cd server && uv run pytest`, `docker build -f deploy/Dockerfile .`
- Story-specific mandated suites here: `test_caddyfile_headers`, `test_env_example_parity`, `test_health_route`, `test_settings_fail_fast`.

### Project Structure Notes

Target tree after this story (subset of ARCH §Complete Project Directory Structure):

```
dalfk-ng/
├── README.md · package.json · pnpm-workspace.yaml · .nvmrc · .gitignore · .editorconfig
├── .env.example · .dockerignore
├── .github/workflows/ci.yml
├── docs/decisions/browser-floor.md
├── apps/web/{react-router.config.ts, vite.config.ts, app/{root.tsx, routes.ts, polyfills.ts}, tests/}
├── apps/admin/{vite.config.ts, src/main.tsx}
├── packages/ui/{package.json, src/{index.ts, tokens.css}}
├── server/{pyproject.toml, .python-version, app/{main.py, config.py, routers/health.py}, tests/}
└── deploy/{Dockerfile, compose.dev.yaml, Caddyfile, web-static/index.html}
```

Variances to record rather than "fix": `deploy/compose.yaml` (production) does not exist yet — Story 4.1; `packages/ui` is named `ui` (not `@dalfk/ui`) so the ARCH command works verbatim; `docs/` is new — `project_knowledge` in `_bmad/config.yaml` already points at it.

### Previous Story Intelligence

None — this is the first implementation story. Git history contains planning commits only (`395078c`, `7b159b3`, `4ae7ba6`), no application code, no `.github/`, no lockfiles.

### References

- Story contract: [Source: `_bmad-output/planning-artifacts/epics.md#Story 1.1`] and [Source: `_bmad-output/planning-artifacts/epics.md#Story 1.2`] (the boundary of what 1.2 owns)
- Initialization commands, floors, template rationale: [Source: `_bmad-output/planning-artifacts/architecture-dalfk-ng-2026-11-22.md#Starter Template Evaluation`] (§Initialization Command, §Selected Starter, "Note: Project initialization … first implementation story")
- CI/CD, environments, hosting shape: [Source: `...architecture...md#Infrastructure & Deployment`]
- Security header set + CSP + noindex: [Source: `...architecture...md#Authentication & Security`] (row "Transport & security headers")
- Server layout, app factory, routers, tests: [Source: `...architecture...md#Complete Project Directory Structure`]
- Pattern law (casing, money, strings, logical properties): [Source: `...architecture...md#Implementation Patterns & Consistency Rules`]
- Device floor & browser matrix: [Source: `_bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22.md#9. Non-Functional Requirements`] (NFR-15), [Source: `...prd...md#7. Project-Type Requirements (Web App)`]
- RTL/typing rules that constrain the root later: [Source: `_bmad-output/planning-artifacts/ux-design-specification-dalfk-ng-2026-11-22.md#Typography System`], [Source: `...ux...md#Implementation Guidelines`]
- Readiness/sequence: [Source: `_bmad-output/planning-artifacts/implementation-readiness-report-dalfk-ng-2026-11-22.md`] (§Result: READY; Story 1.1 = repo init)
- External grounding used for this story: React Router Pre-Rendering docs (`prerender` + `ssr:false` semantics, SPA fallback, "no actions/headers with `ssr:false`"), Vite `build.target` docs (default `baseline-widely-available` = chrome111/edge111/firefox114/safari16.4/ios16.4; syntax-only transforms; `plugin-legacy` for polyfills)

## Dev Agent Record

### Agent Model Used

### Debug Log References

### Completion Notes List

### File List
