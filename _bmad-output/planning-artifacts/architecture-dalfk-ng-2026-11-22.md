---
stepsCompleted: [1, 2, 3, 4, 5, 6, 7, 8]
inputDocuments:
  - _bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22.md
  - _bmad-output/planning-artifacts/product-brief-dalfk-ng-2026-11-22.md
  - _bmad-output/planning-artifacts/ux-design-specification-dalfk-ng-2026-11-22.md
  - _bmad-output/planning-artifacts/ux-design-workflow-handoff.md
  - old-website-screenshots/
  - logo_daralafak.png
workflowType: 'architecture'
project_name: 'dalfk-ng'
user_name: 'BMad'
date: '2026-11-22'
lastStep: 8
status: 'complete'
completedAt: '2026-11-22'
lastEdited: '2026-11-22'
editNote: 'IR disposition fold applied per implementation-readiness-report-dalfk-ng-2026-11-22.md — VA-1 ntfy ACL clause, VA-2 memory-budget row, VA-4 caching one-liner, VA-5 Caddy file_server unified as server of record, VA-6 font preload set decided, VA-7 production-check cadences, VA-8 pdf.js citation + floor provenance + polyfill stance + React 18 fallback, VA-N1 supersession annotations'
---

# Architecture Decision Document

_This document builds collaboratively through step-by-step discovery. Sections are appended as we work through each architectural decision together._

## Project Context Analysis

### Requirements Overview

**Functional Requirements (32, grouped by release):**

- **R1 Public catalog (9 — FR-1..8, FR-32):** paginated/filterable/indexable catalog; the FR-2 five-second answer (nine fields above the fold at 360×640, no scroll); edition relationships enforced acyclic at save; watermarked look-inside; author pages; legal-structure search grouped by type; OG sharing; Edition Archive with non-current framing; the FR-32 what's-new shelf (dated, newest-first, 30-day window, current stock per entry, prerendered and indexable).
- **R1 Admin (5 — FR-9..13):** clone-to-new-edition; jacket-pair capture + Scanner Bridge ingest with server-side cleanup/watermarking; Arabic-first RTL forms with autocomplete-first pickers; per-edition stock states; at most two shared logins with a documented self-serve reset *(pre-fold letter — superseded by the named-accounts + TOTP-only model in §Authentication & Security)*, no RBAC anywhere.
- **R1 Migration (3 — FR-14..16):** data remapped from the legacy SQL dump (books-as-unique-editions, authors M2M, categories, dimensions, stock states) with full reconciliation; media migrated as watermarked jacket pairs + summaries; a single-hop 301 map for every legacy URL.
- **R2 Orders (9 — FR-17..25):** account-free cart surviving reload; one-screen checkout (name/phone/city/note) or prefilled WhatsApp; one Order Ledger across three sources; three taps of truth with timestamps; parrot notifications on three channels; tap-to-act phone links; returning-customer recognition by phone number; printable packing slip carrying the computed total; Gulf welcome mat.
- **R3 Moat (6 — FR-26..31):** Restock Radar over the full change log; one-tap social post; tracked QR posters; OCR-backed search-inside that never exposes raw text; Publish-With-Us path; campaign-tagged shelf URLs.

**Non-Functional Requirements (18) — the ones that drive architecture:**

- **Performance trio (NFR-1/2/3):** Lighthouse ≥ 90 mobile; complete first view ≤ 1 MB compressed; LCP ≤ 2.5 s under mobile throttling — measured on a 2016-era Android. This is the single biggest constraint on the architecture; it dictates server-composed pages, lazy hydration, purged CSS, subset self-hosted fonts (≤ 45 KB above-fold), and image discipline.
- **Prerendered HTML (NFR-16):** the 100 most-visited public URLs complete with JS disabled — all nine FR-2 fields in the initial HTML.
- **Server capacity (NFR-4/5):** p95 ≤ 200 ms for prerendered pages and p95 ≤ 1 s for search at 100 concurrent users, on one server.
- **Content protection (NFR-8):** 100% of published scans watermarked at ingest, migration included, verified by logs + monthly 5% audit — the Filigrane Fortress's enforcement layer (DR-1).
- **Upload trust (NFR-10):** validated types/sizes only (images ≤ 15 MB, PDFs ≤ 50 MB), metadata stripped, server-side processing — ingest optimization is what keeps served summaries at ≤ 5 MB median.
- **Data protection (DR-3/NFR-17):** store only name/phone/city/note per order; 24-month retention then anonymization; one-action staff deletion; deletion propagates to rotating backups; CNDP prior declaration before R2 checkout launches.
- **Operations (NFR-6/7/9/13):** 99.5% uptime on a single server; daily backups with a weekly automated restore test visible in the admin; A-grade auto-renewed TLS; zero developer intervention for routine ops.
- **Accessibility (NFR-14) + RTL (NFR-18):** WCAG 2.1 AA plus a manual Arabic screen-reader pass on five key pages; Arabic UI with faithful mixed-language metadata.
- **Devices (NFR-15):** Android 6+ Chrome, iOS 12+ Safari, latest two desktop versions — the JS and pdf.js feature floor is old by design.

**Scale & Complexity:**

- Primary domain: full-stack web — content-heavy public catalog + operational admin + media pipeline + order ledger on a single cheap droplet.
- Data scale: hundreds of titles; media library of a few GB (jacket pairs + summary PDFs at ≤ 5 MB median); three staff users; modest traffic with launch spikes. SQLite is comfortably in range.
- Complexity level: **medium** — from constraint density (performance on weak 3G, WCAG AA + Arabic screen readers, RTL-only, SEO-preserving migration, watermark enforcement, personal-data compliance, old-device browser floor, a non-technical operating team), not from data or traffic scale.
- Write-rare/read-heavy access pattern: publishes and stock changes are low-frequency, high-signal events — natural invalidation points for page (re)generation, and the feed for the FR-32 shelf and R3 Restock Radar.
- Estimated architectural components: ~14 (public site renderer, admin app, API, database + schema, media ingest pipeline, media serving, search, cart/checkout/ledger, notifications, migration pipeline, SEO surface, auth, backup/restore, analytics/tracking) plus single-server deployment and ops.

### Technical Constraints & Dependencies

**Binding stack decisions (from the brief/PRD — settled, not open):**

- Prerendered/SSR React + FastAPI + SQLite on a single cheap DigitalOcean droplet; admin served from the same host; at most two logins *(superseded — named staff accounts per §Authentication & Security)*; no RBAC; no online payment; no customer accounts (phone number is identity).
- Design system: Tailwind CSS (purged) + headless React Aria / Radix (behavior only, no library CSS, no themed provider) + custom Dar Al Afak tokens and 20 specified custom components.
- RTL is the only build (admin included); logical properties only; Arabic string tables required.
- Brand/type: maroon #BE1348 sampled from the seal, paper/frame/ink tokens with verified contrast; Noto Naskh Arabic (reading) + Noto Sans Arabic (UI) + Source Serif 4 / Source Sans 3 (Latin), self-hosted and subset.
- Summary reader: pdf.js inside an iframe serving the already-watermarked PDF — the browser never receives an unwatermarked file.
- WYSIWYG book description: sanitized server-side on render against an allow-list, scoped to `.book-description`; plain-text excerpt derived separately for OG tags. A security surface (NFR-10).

**Legacy dependencies:** the Django 2.0 SQL dump (data + media paths) as migration input; the legacy URL set for the 301 map; Search Console baseline captured before cutover.

**Known open items to resolve in this ARCH (explicitly undecided):**

1. How prerendering is achieved within the React + FastAPI split (build-time SSG vs. request-time SSR) and where prerendered output is cached/invalidated.
2. Cart persistence across reloads without accounts and without blocking first paint (FR-17).
3. The media ingest pipeline shape: server-side cleanup, watermark, and resize, with the jacket pair and summary scan (and its migration reuse).
4. The FR-29 search-inside OCR index (R3): internal-only design where raw text never reaches the browser.

### Cross-Cutting Concerns Identified

- **Performance-budget enforcement** — every page and component measured against ≤ 1 MB / LCP 2.5 s / Lighthouse ≥ 90 before merge; a blocking release gate, not a warning.
- **Prerender + hydration discipline** — all public content server-composed; overlays (cart, viewer, reader) hydrate lazily and never block first paint.
- **Watermark-at-ingest as an invariant** — one media path, shared by admin ingest and migration; staff cannot bypass; auditable.
- **Sanitization** — server-side allow-list on the WYSIWYG description, unit-tested against XSS fixtures; scoped CSS containment.
- **SEO surface** — canonical URLs, OG/Twitter cards, sitemap, structured data, single-hop 301 map; survives every release.
- **Accessibility + RTL invariants** — WCAG 2.1 AA gates, Arabic screen-reader pass, forced-colors; no physical-direction utilities (review-blocking).
- **Change log substrate** — new editions + stock-state transitions feed FR-32 (30-day window) and R3 Restock Radar (full history); one log, two read surfaces.
- **Stock-state truth** — a single source of truth reflected on next page load; a clone resets to a neutral state; cancellation restores state.
- **Retention + deletion pipeline** — 24-month anonymization job, one-action staff deletion, propagation to rotating backups (DR-3).
- **Notifications** — three channels within 60 s of order creation (NFR-11), with the Ledger — not the sound — as the source of truth.
- **Lightweight, privacy-conscious analytics** — contact taps, QR scans per event, campaign URLs, search-inside usage; must fit the no-JS-crawl and performance constraints.
- **Zero-Nephew operations** — self-serve login reset, backup status in the admin, one-command restore, plain-language errors throughout.
- **Single-server discipline** — CPU-bound media work off the request path; process supervision; cache-first serving under launch spikes.

## Starter Template Evaluation

### Primary Technology Domain

Full-stack web with an unusual split: one **prerendered public site** (SEO-bound, performance-budget-bound), one **client-rendered admin SPA** (auth-gated, no SEO value, tablet-first), and one **Python API server** (FastAPI + SQLite). The binding stack rules out every batteries-included full-stack starter; the selection below is a composite scaffold assembled from current, verified templates (versions verified 2026-11-22), extended with the owner's 2026-11-22 operations inputs (caching slot, self-hosted OpenTelemetry + dashboards, OneDrive off-site backups, Dockerization, Ansible provisioning).

### Starter Options Considered

| Option | Verdict | Reason |
|---|---|---|
| **React Router v7 framework mode** (`create-react-router`) | **Selected** (public site) | Built-in build-time `prerender` (HTML + `.data` files) with `ssr:false` for static-file serving — no Node runtime in production; route loaders run at build time against the catalog; documented browser floor (Chrome 71 / Safari 12.1 / iOS 12.2) matches the NFR-15 matrix; framework mode is "boring technology" — the most-used routing library in React's history, now with document SSR. |
| **Vite + React SPA** (`create-vite react-ts`) | **Selected** (admin) | The admin is behind auth with zero SEO surface; a plain client-rendered SPA is the honest shape. Same Vite toolchain, same React, shares `packages/ui` with the public site. |
| **Lean uv + FastAPI scaffold** | **Selected** (API) | FastAPI 0.165.0 (2026-11-18; Python ≥ 3.11) — the just-added configurable request-body limits serve NFR-10 upload caps directly; `fastapi[standard]` now ships OpenTelemetry support natively. |
| Next.js 16 (`output: 'export'`) | Rejected | Export mode forbids redirects/rewrites/headers (301 map must live in the server anyway); usable-value (ISR, route handlers, image server) mostly unavailable in export; standalone mode adds a second production runtime (Node) to a single droplet; recent self-hosted cache-poisoning advisories illustrate the ops surface. |
| Astro 6 + React islands | Rejected | Zero-JS default is attractive, but our pages hydrate React nearly everywhere (cart badge in the global header, thumb bar, three overlays) and the whole component kit is React — a second authoring model without removing our real hydration weight. |
| TanStack Start 1.0 | Rejected | Stable only since 2026-10-13 with a recent reflected-XSS CVE; wrong maturity point for a Zero-Nephew maintenance posture. Revisit for any future ground-up rewrite. |
| Vike (ex-vite-plugin-ssr) | Rejected | Closest technical competitor, same capability; smaller ecosystem and documentation base. RRv7 wins on maintainability-by-AI-agents and long-term familiarity. |
| Official `full-stack-fastapi-template` | Rejected | Ships PostgreSQL + Celery + Docker/Traefik compose machinery — contradicts binding SQLite/single-droplet/no-RBAC decisions. |
| Hand-rolled SSG (react-dom/server + scripts) | Rejected | Re-solves solved problems (routing, head management, data loading, client nav payloads) that RRv7 framework mode provides; convention-following frameworks keep AI implementation consistent. |
| Grafana Cloud free tier | Rejected (monitoring backend) | Owner preference: fully self-hosted. Recorded as the documented fallback if VPS resources ever become constrained — instrumentation stays OTel either way. |

### Selected Starter: Composite foundation — `create-react-router` + `create-vite` + `uv`/FastAPI, one repo, Docker/Ansible-delivered

**Rationale for Selection:**

1. **The build output is what the droplet actually runs.** RRv7's `ssr:false` + `prerender:true` emits plain static HTML + assets + `.data` navigation payloads. Production becomes: Caddy's `file_server` serving web-static and media directly — the decided server of record (VA-5 fold; NFR-4's concurrency headroom on a 1-vCPU-class droplet) — with one Python process (FastAPI) behind it serving the API and the admin SPA. No Node server, no second runtime to supervise, patch, or pay RAM for — the single-cheap-droplet constraint honored structurally.
2. **The browser floor is documented, not hoped for.** RRv7 runs on the ES2018 + `globalThis` baseline (Chrome 71, Edge 79, Safari 12.1, iOS Safari 12.2, Firefox 65 — the stated provenance of the floor numbers; iOS 12.0/12.1 lack `globalThis`, so iOS 12.2 is the practical hydration floor while prerendered content stays fully readable without JS per NFR-16), which aligns with NFR-15's matrix (Android 6+ Chrome, iOS 12+ Safari). Vite 8's default target (`baseline-widely-available`, Chrome 111/Safari 16.4) must be overridden — `build.target` set to the floor is a named configuration step, not an assumption. Because esbuild's target downlevels syntax only (it adds no API polyfills), the app bundle names its floor mechanism on the record — plugin-legacy-class core-web polyfills for post-ES2018 APIs, or the deliberate "prerender-first, interactivity enhanced" stance (decided in Story 1.1) — and **React 18 is the documented fallback** if React 19's runtime floor proves higher on the reference devices: a configuration swap within RRv7, not an architectural change.
3. **Write-rare catalog meets build-time prerendering.** Staff publish a few editions a week; a publish/stock-change event regenerates the affected pages. RRv7 loaders run at build time, so the nine FR-2 fields land in the HTML with zero client data fetching (NFR-16).
4. **One design system, two consumers.** `packages/ui` (Tailwind v4.3 `@theme` tokens, headless Radix overlays + React Aria form controls, the 20 custom components) is shared by the public site and the admin — the UX spec's component inventory gets one home.
5. **Boring, maximum-documentation tooling for AI agents and the Zero-Nephew future.** Every piece (React Router, Vite, FastAPI, SQLAlchemy, Tailwind, uv, Caddy, Docker, Ansible) is mainstream with deep documentation; nothing requires a framework specialist to keep lights-on.
6. **Reproducible operations as a first-class layer (owner input).** The runtime ships as a multi-stage Docker image (Node stage builds both frontends → static output baked into a slim uv-based Python image); Compose runs app + Caddy + the observability trio on the droplet with SQLite and media as volumes; an Ansible playbook turns a fresh VPS into the serving site — provision, harden, deploy, seed-restore from the latest backup — in one command.

**Initialization Command:**

```bash
# Repo root — JS workspace (Node 20.19+ or 22.12+)
pnpm create react-router@latest apps/web
pnpm create vite@latest apps/admin -- --template react-ts
# Tailwind v4 into the shared design system
pnpm --filter ui add tailwindcss @tailwindcss/vite

# Python API (uv 0.13.x; Python 3.13)
uv init --python 3.13 server
cd server
uv add "fastapi[standard]" "sqlalchemy>=2.1" alembic python-multipart
uv add opentelemetry-instrumentation-fastapi
uv add --dev pytest httpx ruff
```

**Architectural Decisions Provided by Starter:**

**Language & Runtime:**
TypeScript everywhere on the frontend (React 19, RRv7.18.x, Vite per the create-react-router template pin); Python 3.13 + FastAPI 0.165 + SQLAlchemy 2.1 on the server. Node is a build-time dependency only.

**Styling Solution:**
Tailwind CSS v4.3.x via the first-party `@tailwindcss/vite` plugin, CSS-first `@theme` configuration — the Dar Al Afak tokens (brand scale, ink/paper, stock semantics, type scale) live in the theme as the single source of truth. No library CSS from Radix/React Aria (headless-only rule inherited from the UX spec).

**Build Tooling:**
Vite (esbuild/Rolldown) for both frontend apps. `react-router build` → static prerendered output in `build/client/`; `vite build` → admin SPA bundle. `build.target` pinned to RRv7's documented floor. A multi-stage Dockerfile produces the deployable image; Compose runs app + Caddy 2.11 (automatic TLS issuance/renewal — NFR-9 by configuration, not ceremony) + the observability trio, with SQLite and media as volumes.

**Testing Framework:**
Left as an explicit step-04 decision (Vitest + Testing Library frontend; pytest + httpx against the FastAPI app + SQLite fixtures backend) — the templates' defaults here are minimal and should be chosen deliberately, including the XSS-fixture tests the UX spec mandates for the description sanitizer.

**Code Organization:**
Single repo, `pnpm` workspace + uv project:

```
dalfk-ng/
  apps/web/       # create-react-router — prerendered public site
  apps/admin/     # create-vite react-ts — client-rendered admin SPA
  packages/ui/    # tokens, primitives, 20 custom components, string tables
  server/         # uv-managed FastAPI app (routers/services/schemas)
  deploy/         # compose.yaml, Caddyfile, ansible/ (provision+deploy+restore),
                  # backup scripts (local rotation + rclone → OneDrive)
```

**Development Experience:**
RRv7 dev server with HMR for the public site; Vite HMR for the admin; `uv run uvicorn --reload` for the API. FastAPI ships an official coding-agent skill (`uvx library-skills`) that keeps AI implementers on current FastAPI patterns — directly useful for this project's AI-implemented future.

**Operations, observability & deployment posture (owner inputs, folded in 2026-11-22 — detailed decisions land in later steps, slots recorded here):**

- **Caching:** the prerendered static file is the primary cache — pages regenerate on publish/stock-change events; hashed assets get immutable cache headers; HTML gets short-TTL/ETag semantics so regenerated pages are picked up on next load — the rebuild window itself is the freshness bottleneck, and FR-12's post-fold PRD letter now states it explicitly ("next load after the regeneration window, target ≤ ~3 minutes at catalog size"); media gets versioned long-cache URLs. The full prerender/regeneration/invalidation architecture is a named decision slot (open item #1) in the rendering step.
- **Observability — fully self-hosted (owner decision 2026-11-22):** instrument FastAPI with `opentelemetry-instrumentation-fastapi` (0.66b2; FastAPI's `standard` extras ship OTel support natively), exporting OTLP directly to a light self-hosted stack on the same VPS: **VictoriaMetrics single** (metrics; native OTLP ingest) + **VictoriaLogs** (logs; native OTLP ingest since v0.29) + **Grafana OSS** (dashboards + alerting; VictoriaLogs datasource ships with Drilldown for point-and-click log triage). All single-binary services in the same Compose file as the app — no external SaaS, no ClickHouse-class memory (rules out SigNoz/Uptrace), far lighter than Prometheus+Loki+Tempo. OTel instrumentation stays vendor-neutral: repointing to any backend later (including hosted) is configuration, not code.
- **No trace backend at R1:** a single-service app gets its diagnostic value from structured logs (request-id, route, latency, error stacks) plus metrics; VictoriaTraces is the same-family upgrade if that ever changes.
- **Error dashboarding:** Grafana over VictoriaLogs with severity filtering; alert rules on error-rate and latency p95 notify through the existing email channel (the parrot's email leg reused — one notification subsystem, two uses).
- **Two dashboarding planes:** *system health* in Grafana (above); *product usage* (contact taps, per-event QR scans, campaign URLs, search-inside usage — SC-11/SC-12) is domain data recorded server-side in our own SQLite event log and surfaced in a small Arabic-RTL stats surface inside the admin. No third-party client-side trackers — honoring DR-3's privacy regime, the ≤ 1 MB first-view budget, and the no-JS crawl simultaneously.
- **Uptime (NFR-6) — one honest caveat:** a probe running on the same VPS cannot see VPS-level outages. Options: (a) a tiny second vantage point — a micro droplet (~$4–6/mo) running a 20-line health-check cron, provisioned by the same Ansible playbook, doubling as the disaster-recovery staging target; (b) any always-on machine outside the VPS; (c) accepted minimum: on-box health checks that catch app-level failures but not droplet/network outages. Choice confirmed in the deployment step.
- **Backups (NFR-7 + owner addition):** daily automated backup of the database (via SQLite's online-backup mechanism, never a raw copy of a live WAL file) and the media library, rotated locally; then periodic off-site sync to the shop's **OneDrive via rclone**, on its own documented retention window so DR-3's "deletion propagates as copies age out" holds off-site too. Weekly automated restore test (NFR-7) runs against the local copy; backup status visible in the admin; restore stays a documented one-command operation.
- **Deployment:** Docker Compose on the droplet — app + Caddy 2.11 (automatic TLS issuance/renewal: NFR-9 by configuration) + the observability trio; SQLite, media, and telemetry data as volumes. **Sizing note:** with the self-hosted observability stack and media-processing spikes, plan a 2 GB droplet (~$12/mo class); 1 GB is too tight. **(Amended 2026-11-23, owner decision C:** the owner took the 1 GB class (~$6/mo) on a Debian 13 host with the memory controls made load-bearing — ≥ 4 GB swap, tightened builder heap, deferred rebuilds during ingest — Story 4.5's load test measures the real box before the flip, and a 2 GB bump at the Story-4.6 flip gate is pre-authorized if the measurements demand it.**)** Ansible playbook = droplet creation, SSH hardening + firewall, Docker install, stack deploy, and seed-restore from the latest backup — a fresh VPS serving the full site in one command, doubling as the disaster-recovery runbook. The owner-facing surface stays thin wrappers (`deploy.sh`, `restore.sh`) so Zero-Nephew holds; Ansible is the documented developer path.

**Compatibility caveats carried forward (decided in later steps, recorded now):**

- pdf.js current (v6.x) legacy builds require Chrome 125+/Safari 18+ (floor raised in May 2026) — far above our floor. The SummaryReader needs a pinned pdf.js line whose legacy build covers Android 6/iOS 12, inside the sandboxed iframe, with a graceful fallback. A named decision slot in the rendering step.
- pnpm workspace Node version: 20.19+ / 22.12+ (build machines and CI only — not the droplet).
- Grafana Cloud free-tier retention is 14 days — fine for operational telemetry; anything the business needs long-term (order statistics, usage trends) lives in our SQLite event log, not in telemetry. (Recorded for completeness; the default is the self-hosted stack above.)

**Note:** Project initialization using these commands should be the first implementation story.

## Core Architectural Decisions

### Data Architecture

| Decision | Choice (version verified 2026-11-22) | Rationale | Affects |
|---|---|---|---|
| Database | SQLite, WAL mode, `busy_timeout` 5s, `foreign_keys` ON | Binding. WAL gives concurrent reads during writes; one-writer discipline: every write flows through the FastAPI process; the on-droplet builder reads via the API, never the file | All components |
| Data access layer | SQLAlchemy 2.1 ORM (2.1.9) + Alembic migrations | Binding-friendly, boring, typed; Pydantic v2 schemas at every API edge; thin repository/service layering | server/, API |
| **Prerendering & caching (open item #1)** | **Event-triggered full rebuild on-droplet**: a Node builder container in Compose reruns `react-router build` when catalog events land (publish / unpublish / stock change / ingest complete), debounced; output writes to the static volume Caddy's `file_server` serves (server of record per the VA-5 fold); stale-until-regenerated (~1–3 min at catalog size); CI builds JS + server code only — the first prerender runs on the droplet against the live DB | The catalog is write-rare and events happen at runtime via the admin; CI-only builds would go stale and request-time SSR would reintroduce a Node runtime. The static file IS the cache: immutable `Cache-Control` on hashed assets, short-TTL/ETag HTML, versioned long-cache media URLs. Home/shelf/category/sitemap regenerate with every event, keeping FR-32 honest. Targeted regeneration deferred until full rebuilds exceed ~5 min | apps/web, builder container, Caddy static serving, admin publish flow |
| Build-time data access | RRv7 loaders fetch the FastAPI HTTP API | One implementation of each query (Python) — no TS/SQL duplication drift; the API is up wherever builds run (droplet compose, CI) | apps/web loaders, server/ |
| **Media ingest pipeline (open item #3)** | One pipeline for Scanner Bridge + migration: validate (NFR-10 limits + content sniffing) → Pillow 13.0.0 (resize to UX breakpoints, strip metadata, seal watermark, WebP + JPEG variants) → pikepdf 10.18.2 (watermark stamp on every page, linearize) → **Ghostscript downsampling pass** (≤ 5 MB median, FR-4) → store versioned → audit-log (NFR-8) | Enforcement invariant (DR-1): staff cannot bypass; migration media flows through the same path. Execution: in-process asyncio worker + ProcessPoolExecutor, backed by a SQLite **jobs table** (status/retry/admin visibility «جارٍ المعالجة…»; restart-safe); promotable to a worker container later without schema change | server/, admin, migration, media serving |
| HTML sanitizer | nh3 0.3.8 (ammonia bindings) | The maintained bleach successor; allow-list `p ul ol li strong em br a[href]`, stripped `script/style/handlers/iframe/object/inline-style`, scoped to `.book-description`; plain-text excerpt derived server-side for OG; XSS-fixture unit tests mandated | server/, DescriptionPanel |
| Change log + analytics | Two append-only SQLite tables: `change_log` (new_edition, stock_transition, … — feeds the FR-32 30-day shelf and R3 Restock Radar full history) and `analytics_events` (contact taps, QR scans, campaign landings — no PII) | One log substrate, two windowed read surfaces (FR-32 vs FR-26 deliberately different windows); product analytics live in our DB, not third-party trackers (DR-3, ≤ 1 MB budget, no-JS crawl) | schema, admin stats, shelf, R3 |
| Search (v1) | SQLite FTS5 + unicode61 tokenizer + Arabic normalization (strip tashkeel, fold alef forms) at index and query time; runtime `/api/search` grouped by legal-structure facet | Exact-match per PRD v1; grouping is a facet query over FTS hits. R3: a separate page-anchored OCR FTS table that never serializes raw text to clients | server/, SearchResultGroup |
| Scheduled jobs | APScheduler 3.11.x in-process (24-month anonymization per DR-3, weekly `PRAGMA quick_check`); host-level cron for backup + rclone→OneDrive scripts **and the production-check cadences (VA-7 fold): weekly production Lighthouse capture, TLS-grade scan on Caddy's renewal event, pdf.js pin-review tickler against the NFR-15 floor (Story 4.4)** | App-level data jobs in-app; infra and verification jobs in cron; no queue infrastructure | server/, deploy/ |
| Legacy migration | One-shot, re-runnable Python import pipeline (Django SQL dump → books-as-editions schema) with dry-run report listing every skipped row (FR-14/15) | Nothing silently dropped; reconciliation counts; media migrates through the ingest pipeline so watermarking applies (SC-5/6) | server/ (migration module) |

**Explicit rejections:** Redis/Celery (nothing in this workload pays for them); request-time React SSR (reintroduces a Node runtime); TS-side SQL queries (drift risk); event-sourcing machinery (append-only tables suffice).

### Authentication & Security

| Decision | Choice (version verified 2026-11-22) | Rationale | Affects |
|---|---|---|---|
| Account model | **Named staff accounts** (owner decisions 2026-11-22 — supersedes FR-13's "at most two shared logins"): each person who works the catalog signs in as themselves. Identical working permissions for all, except a single `can_manage_users` flag granted to **the boss and the uncle** — either can add or deactivate helper accounts (e.g., new back-office help for Chafika and Mohcine). No roles, no permissions UI beyond one flag per account | Attribution was the owner's requirement ("which person added which book"); delegation is now explicit — the flag is per-account capability, not a role hierarchy. **PRD delta flagged for the next edit pass** | apps/admin, server/, schema |
| Staff authentication | **Authenticator-code-only** (owner decision 2026-11-22): staff log in with account name + 6-digit Google Authenticator code — **no passwords for staff accounts**. pyotp 2.12.1 verifies TOTP; `qrcode` 8.0.0 renders the enrollment QR at account creation; per-account failed-attempt backoff (10 failures → 5-min lock) on top of the 5/min/IP login rate limit | The code IS the credential (single factor) — one field of friction, nothing to memorize or write down, rotating every 30 s. Lost phone = a manager re-issues the QR via user management (old secret invalidated); no developer, no email dependency. Supersedes the earlier "No TOTP" note, which addressed TOTP as a *second* factor on passwords | apps/admin login, server/ |
| Owner authentication | Password (argon2-cffi 25.1.0, Argon2id) + `can_manage_users`; optional TOTP enrollment available to the owner for the same experience | The boss holds account management alongside the uncle; his recovery is independent of staff secret handling | server/, apps/admin |
| Session mechanism | Server-side-signed cookie sessions (HttpOnly, `Secure`, `SameSite=Strict`, ~12 h sliding expiry) | Same-origin serving; JWT rejected (a handful of accounts solve nothing; revocation becomes ceremony) | apps/admin, server/ |
| **Self-serve reset (FR-13)** | Owner: emailed magic link (parrot's SMTP reused) + documented one-command SSH script fallback. Staff lockout/lost phone: a manager re-issues the TOTP QR through user management | Every recovery path is owner-runnable with zero developer involvement (SC-4); per-account recovery means one person's lockout never touches another's access | server/, deploy/ runbook |
| CSRF / CORS | Same-origin everywhere in production; `SameSite=Strict` + Origin/Referer validation on mutating admin endpoints; no CORS headers (dev uses the Vite proxy) | The admin SPA and API share one origin; CSRF surface closed structurally | server/, apps/admin |
| Transport & security headers | Caddy: TLS + HSTS + `X-Content-Type-Options`, `Referrer-Policy`, minimal `Permissions-Policy`; CSP `default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'` (Radix/React Aria inline positioning); `img-src 'self'; frame-src 'self'` (same-origin pdf.js iframe); `frame-ancestors 'none'` on admin; FastAPI: `X-Robots-Tag: noindex` on `/api` and `/admin`; header set asserted by CI test — **amended 2026-11-23 (sprint change proposal)**: `script-src` carries `'unsafe-inline'` because RR7 prerendering ships per-page hydration data as inline scripts; a builder-generated global hash list cannot cover per-page data, and a per-page meta CSP fails the two-policy intersection rule against the header policy (nonce support in RR7 unclear). Compensating controls: nh3 sanitizer allow-list (no user-supplied inline script path), no third-party JS (DR-3), all other directives unchanged and strict, and the compose-smoke hydration gate (Story 1.13) makes header regressions visible in CI. Strict script-CSP revisitable post-cutover as an optional backlog item | Headers set once at the proxy for all responses; regressions become failing tests (NFR-9 verified by external TLS scan) | deploy/ (Caddyfile), CI |
| Upload hardening (NFR-10) | Content-based validation: magic-byte sniffing, Pillow parse-verification (images), pikepdf parse-verification (PDFs); Caddy + FastAPI 0.164+ body limits as the outer belt; **ClamAV rejected** (a heavy container guarding inputs that can only come from trusted staff logins; parse-or-reject ingest plus Ghostscript re-encoding strips anything executable) | Staff camera uploads are untrusted in size, not in origin; the ingest boundary is the sanitizer | server/, deploy/ |
| Data at rest | No application-level DB encryption (documented decision): TLS protects transit; phone numbers must stay queryable for FR-23 returning-customer lookup; whole-file encryption adds key ceremony no threat in this model answers. Compensating controls: DR-3 minimization, 24-month anonymization, one-action deletion, documented trust boundary on the OneDrive backup copy (the shop's Microsoft account) | Honesty over theater; the deletion pipeline (DR-3/NFR-17) is the actual lifecycle control | server/, deploy/ runbook |
| Public anti-abuse | slowapi 0.1.10 (in-memory — single-process consistency): login 5/min/IP · order submission 10/min/IP · search 60/min/IP; checkout honeypot field; Moroccan + GCC phone validation (FR-18); **no CAPTCHA anywhere** | The UX spec's "one step of friction" rule; a silently-discarded honeypot plus rate limits is the dignified answer | server/, checkout form |
| Audit attribution (owner requirement 2026-11-22) | Every catalog mutation, order-state transition, ingest job, **and account-management action** (user created / deactivated / TOTP re-issued) records the acting account: `change_log.actor`, timestamped, one place — plus the same correlation IDs in OTel logs | "Nothing depends on memory" extended to accountability and to delegation itself | schema, admin, OTel |
| Secrets | Compose `.env` via pydantic-settings, never in the repo; rclone/OneDrive credentials live only on the droplet | Boring and sufficient | server/, deploy/ |

**Explicit rejections:** JWT, RBAC/role trees, ClamAV, CAPTCHA, application-level DB encryption — ceremony that answers no threat in this shop's model.

**PRD deltas flagged (owner corrections, 2026-11-22):** (1) FR-13's "at most two shared logins" → named staff accounts, identical working permissions, user management restricted to flagged manager accounts (boss + uncle); (2) staff authentication = authenticator-code-only, no passwords. Both to be reflected via the PRD edit pass so implementation-readiness stays aligned.

### API & Communication Patterns

| Decision | Choice (version verified 2026-11-22) | Rationale | Affects |
|---|---|---|---|
| API style | REST/JSON under a single `/api` prefix, no version ceremony; FastAPI's auto-generated OpenAPI is the documentation, gated behind admin auth in production | The only consumers are our own frontends in the same repo; versioning starts the day an external consumer appears, not before. OpenAPI also feeds AI implementers | server/ |
| Error handling standard | One consistent error envelope (machine code + field errors + Arabic plain-language message per the UX spec); no stack traces ever reach a client (NFR-10 acceptance); every request carries an OTel correlation ID | Support questions map to log lines; the visitor sees «الملف أكبر من 15 ميغابايت…»-style messages, never «حدث خطأ» | server/, apps/* |
| **Parrot notification (NFR-11, R2) — free posture (owner decision 2026-11-22)** | **Tablet sound + self-hosted ntfy push + email.** ntfy (open source, single Go binary) joins the Compose stack; staff install the ntfy Android app, subscribe to the orders topic, get instant pocket alerts — zero cost, no template approvals, no vendor. **The orders topic is ACL-protected (VA-1 fold): per-device access tokens issued at enrollment, unauthenticated subscribe/publish rejected (403), push payloads minimized per DR-3 — order id + Arabic notice only; customer details are read from the Ledger, never broadcast.** The same topic carries Grafana alert rules (backup failure, ingest errors): one notification subsystem, several uses. Email leg: the shop's existing mailbox over SMTP, sent through the jobs table with retry. WhatsApp's role stays the free `wa.me` tap-to-chat (FR-22) and the prefilled checkout message (FR-18) — no API, no spend | "Go on free solutions" (owner) — every operating cost stays at zero; the 60-second promise (NFR-11) and same-day close (SC-7) hold on a fully self-hosted stack. **PRD delta flagged: FR-21/NFR-11 channel list "WhatsApp" → "ntfy push"** | server/ (notification service), deploy/ (compose), R2 ledger |
| Ledger freshness | 30-second polling on the Ledger page + Web Audio parrot (tap-to-arm once, per browser autoplay policy); channel fires server-side on order creation, independent of any open tab | Dead simple, works on the oldest counter-tablet browser; SSE deferred until polling proves insufficient | apps/admin, server/ |
| Order submission (R2) | `POST /api/orders`: server re-validates every book ID and **computes the total from fixed prices** — the client's displayed total is guidance, never trusted (FR-18); honeypot + rate limits (Category 2); ledger entry `source=web`; notifications fire; response carries the DR-4 promise («طلبك أُرسل، سنتصل بك») | Security honors the PRD's own framing: the total is preparer guidance, so it must be authoritative where it's computed | server/, checkout |
| Tracked surfaces (SC-11/12) | Server-side event ingestion: `POST /api/events` from the SPA; QR/campaign tags parsed server-side from URL parameters (FR-28/31) into `analytics_events` | No third-party client JS ever — DR-3 privacy, ≤ 1 MB budget, no-JS crawl | server/, apps/web |
| Search endpoint | Runtime `/api/search` (FTS5 + Arabic normalization from Data Architecture), grouped by legal-structure facet; empty state per FR-6 | Search results are dynamic by nature — only the *entry points* are prerendered | server/, SearchResultGroup |

**Explicit rejections:** GraphQL (one consumer, no query flexibility needed); WebSockets (one-way alerts need polling at most); WhatsApp/Twilio APIs (owner's free-solutions decision — recorded above with the PRD delta); CAPTCHA.

### Frontend Architecture

| Decision | Choice (version verified 2026-11-22) | Rationale | Affects |
|---|---|---|---|
| **Cart persistence (open item #2)** | **Zustand 5.x + persist middleware → `localStorage`** — versioned schema with migrations, capped ~100 line items; store hydrates *after* first paint; count badge updates via `aria-live` per the UX spec | The cart is pure client state: the server never needs it until checkout; the prerendered page is complete without it (NFR-16); survives reloads (FR-17); no account, no server round-trip, no first-paint cost. Rejected: Context+reducer (re-render waste), Redux Toolkit (ceremony), IndexedDB (overkill), cookie-carts (bytes on every request for nothing) | CartSheet, header badge, checkout |
| Form architecture | Admin forms (book editor, clone flow, user management): **react-hook-form 7.92** wrapping React Aria fields. Checkout (4 fields): React Aria's own field state per the UX spec's blur-validation and phone-hint rules | Complex forms need RHF's dirty-state and validation wiring; accessibility comes from React Aria either way; the checkout stays dependency-light | apps/admin, checkout |
| Routing | Public: RRv7 framework-mode file routes (decided in the starter). Admin: **react-router declarative mode** — same library family, no second router concept; an auth-gated SPA has no framework-mode needs | One mental model across both apps | apps/web, apps/admin |
| Bundle discipline (NFR-2/3 enforcement) | Route-level splitting; **CartSheet, JacketPairViewer, SummaryReader and pdf.js behind dynamic imports** — pdf.js enters no bundle until the reader opens; fonts per the UX spec (self-hosted, subset, ≤ 45 KB; preloaded set decided per VA-6: **Naskh 700 + Sans 600**, remaining weights via `font-display: swap`); images server-generated (WebP + JPEG variants, srcset, explicit dimensions). CI gates: Lighthouse CI ≥ 90 + LCP ≤ 2.5 s + a ≤ 1 MB first-view network capture on the 10 most-visited book pages — **blocking merge gates** | The performance trio is the constitution (step-2 analysis); the UX spec makes budgets review-blocking — the pipeline makes them mechanical | apps/*, CI |
| **pdf.js pin** | **pdfjs-dist 2.16.x legacy build** in the sandboxed iframe (strict sandbox attributes + CSP), opt-in on tap; a scheduled pin-review task (host-cron tickler, Story 4.4) re-evaluates whenever the NFR-15 device floor rises | The last ES5-compatible line — its legacy build covers Android 6 Chrome / iOS 12 Safari, where current pdf.js (v6 legacy, Chrome 125+/Safari 18+) breaks on our *median* device. CVE-2024-4367 contained by: only trusted staff-uploaded scans are ever rendered; the sandbox prevents same-origin escape; the surface is opt-in | SummaryReader (FR-4) |
| OG / share surfaces | Per-book `og:image` = the cover's JPEG variant (WhatsApp-safe); OG excerpt = server-derived plain text (Category 1) | The unfurl is a designed product surface (FR-7); JPEG avoids WhatsApp's WebP unfurl quirks | apps/web head, server/ |
| Component inventory & invariants | The 20 custom components live in `packages/ui` with Arabic string tables (NFR-18), token-only styling, logical properties only (review-blocking), headless primitives only — all governed by the UX specification's Custom Components and Implementation Roadmap (Phase 1 = the FR-2 contract) | Not re-decided here — recorded as binding from the UX phase; architecture aligns with its 5-phase roadmap | packages/ui, apps/* |

**Explicit rejections:** client-side totals as authoritative (server computes); CSS-in-JS runtime (Tailwind purged only); second router library for the admin; icon fonts (inline SVG per the UX spec).

### Infrastructure & Deployment

| Decision | Choice (version verified 2026-11-22) | Rationale | Affects |
|---|---|---|---|
| CI/CD | **GitHub Actions + GHCR** (owner decision): lint (ruff + oxlint/eslint) → typecheck (tsc + pyright) → tests (pytest + httpx on SQLite fixtures; Vitest + Testing Library) → multi-stage Docker build → **blocking** Lighthouse CI ≥ 90 + LCP ≤ 2.5 s + ≤ 1 MB first-view capture → Ansible deploy on merge to `main`; Alembic migrations on deploy; builder runs the first full prerender; `deploy.sh` remains the manual wrapper | Free for public repos and generous for private; the boring default; every gate mechanical and blocking | .github/workflows, deploy/ |
| Cutover runbook (J-9) | First-class scripted artifact in `deploy/`: Search Console baseline pre-cutover (SC-2) → admin freeze → final legacy import → 301 map activation → DNS flip → post-cutover crawl validation (0 × 404) | Migration is a Release-1 deliverable, not an afterthought (FR-14/15/16); the runbook is checklisted and re-runnable | deploy/, server/ (migration) |
| Environments | Local prod-like Compose for development; **no separate staging droplet**; the Ansible fresh-VPS + seed-restore path doubles as staging validation, and the weekly NFR-7 restore test exercises the same machinery | Zero-cost posture (owner); one production environment honestly maintained beats two environments pretended | deploy/ |
| **Uptime probe (NFR-6)** | **Free external prober** (owner decision — UptimeRobot-class, 5-min interval, alerts → email + ntfy) on the public URL, **plus** on-box Grafana health checks alerting via ntfy as defense in depth | Physics: the probe must live outside the box it watches; zero cost; the on-box plane catches app-level faults, the external plane catches droplet/network outages | deploy/, observability |
| Hosting shape | Single DigitalOcean droplet (2 GB class — **amended 2026-11-23, owner decision C: 1 GB class on a Debian 13 host, swap load-bearing, measured 2 GB bump pre-authorized at the flip gate**; see the epics decision record); Compose services: app, Caddy 2.11, builder, VictoriaMetrics, VictoriaLogs, Grafana, ntfy; volumes: SQLite, media, telemetry | The 2 GB note from the starter (1 GB too tight with media spikes — *amended 2026-11-23: the owner took the 1 GB envelope with Story 4.5 as the measuring instrument*); all single-binary services | deploy/ (compose) |
| Memory budget (2 GB droplet) | Per-service `mem_limit`s (the app's limit sized above the ingest spike), Ansible-provisioned swap file, Node heap cap (`--max-old-space-size`) on the builder, builder-defers-while-ingesting rule; a full rebuild during a large-summary ingest is a named load-test scenario | The OOM-killer must never pick the one writer; the dangerous coincidence (full Node rebuild × Ghostscript spike) is budgeted, not hoped away; documented fallback: vertical bump to 4 GB (consistent with the existing scaling stance) | deploy/ (compose, ansible), Stories 4.1/4.5 |
| Scaling strategy | Deliberately none: vertical droplet bump only if measurement demands; Cloudflare proxy documented as a future option, not a default | NFR-4's 100-concurrent load test validates the shape; premature scaling is the anti-KISS | — |
| Zero-Nephew runbook surface | `deploy.sh` / `restore.sh` thin wrappers; bilingual runbooks (Arabic-first explanations, English commands); backup status + ingest job status visible in the admin | The owner-facing surface stays two commands and one screen (SC-4, NFR-13) | deploy/, apps/admin |

### Decision Priority Analysis

**Critical (block implementation):** prerendering/regeneration architecture (Data); media ingest pipeline with watermark invariant (Data); account model + staff TOTP-only auth (Auth — owner-corrected); free parrot posture via ntfy (API/Comms); cart persistence (Frontend); pdf.js 2.16 pin (Frontend); blocking performance gates (Frontend); CI/CD + cutover runbook (Infra).

**Important (shape architecture):** FTS5 + Arabic normalization; change log + analytics tables; observability stack + uptime probe; backups → OneDrive with DR-3-aligned retention; security headers + anti-abuse; scheduled-jobs split (APScheduler vs cron).

**Deferred (post-MVP, with rationale):** targeted page regeneration (when full rebuilds exceed ~5 min); SSE for the ledger (when polling proves insufficient); the FR-29 OCR index design details (R3 — the 50-book pilot is the gate; the constraint "raw text never serialized" is already fixed in Data Architecture); Restock Radar personalization + social flywheel + QR/campaign surfaces (R3 scope, slots recorded); Cloudflare/CDN (only if measurement demands); hosted-Grafana fallback (only if VPS resources become constrained).

### Decision Impact Analysis

**Implementation sequence (dependency-ordered, not a schedule):**

1. Repo initialization via the starter commands — the first implementation story
2. Schema + Alembic + `change_log`/`analytics_events` (everything downstream reads these)
3. Media ingest pipeline + watermarking (SC-5's "from day one" invariant — build before any media exists)
4. Builder + public templates + the FR-2 contract validation at 360×640
5. Auth/accounts + admin framework (actor attribution wired from the start)
6. Legacy migration pipeline + 301 map + cutover runbook
7. Observability + backups + ntfy + uptime probe (the ops plane)
8. Cart → checkout → ledger (R2)
9. R3 slots (OCR index, radar, flywheel) behind their pilot gates

**Cross-component dependencies:**

- Publish/stock events → `change_log` → builder rebuild → static volume → Caddy/FastAPI serving (the freshness spine)
- Jobs table ↔ admin ingest visibility ↔ OTel (one pipeline, three observers)
- Session identity ↔ `change_log.actor` ↔ user management (attribution spine)
- `analytics_events` ↔ admin stats surface ↔ SC-11/12 measurement
- Performance gates ↔ every merge (NFR-2/3 as mechanical law)
- **Three PRD deltas flagged for the edit pass:** named staff accounts + manager flag (FR-13); staff TOTP-only auth; FR-21/NFR-11's WhatsApp leg → ntfy push

## Implementation Patterns & Consistency Rules

### Pattern Categories Defined

**Critical conflict points identified:** 9 areas where independent AI agents would otherwise diverge — JSON casing, database naming, API naming, code/file naming, time handling, event grammar, response/error shapes, test location, and loading/error UX. Each is settled below; agents implement, they do not re-choose.

### Naming Patterns

**Database naming** (one `MetaData` naming convention owns all of it):

- Tables: plural `snake_case` — `books`, `editions`, `authors`, `staff_accounts`, `orders`, `change_log`, `analytics_events`, `ingest_jobs`
- Columns: `snake_case`; FKs: `<singular>_id` (`book_id`, `actor_id`); indexes: `ix_<table>_<column>`; constraints auto-named via convention metadata
- Booleans read as adjectives: `is_current`, `can_manage_users`, `is_published`

**API naming:**

- Plural resource nouns under `/api`: `/api/books`, `/api/orders`, `/api/events`
- Route params: `{id}`; no verbs in paths — state/actions are POST sub-resources (`/api/orders/{id}/transitions`)
- Query params `snake_case` (`stock_state`, `page`)

**Code naming:**

- React components `PascalCase.tsx` matching the UX spec's 20-component inventory (`EditionPassport.tsx`, `StockChip.tsx`, `CartSheet.tsx`)
- Hooks `useThing.ts`; TS utilities `camelCase.ts`; Zustand stores `cartStore`/`ledgerStore` (one store per domain, never one global store)
- Python modules `snake_case.py`; services verb-based (`ingest_media`, `regenerate_public_pages`), repositories noun-based (`books.by_slug`)
- **JSON casing: `snake_case` everywhere** (owner decision 2026-11-22) — API payloads, TS types, localStorage schemas, event payloads; no alias generators, no mapping layers, no drift

### Structure Patterns

**Project organization:**

- `server/app/routers/` (HTTP) → `services/` (business rules) → `repositories/` (SQLAlchemy); schemas in `schemas/`; the one exception: the media pipeline lives in `services/media/` with its own job runner
- `apps/web/app/routes/` — RRv7 framework-mode file routes; page composition in `apps/web/app/components/pages/`
- `packages/ui/src/{tokens,primitives,components,strings}` — the design system per the UX spec; each of the 20 components carries a co-located `strings.ts` (Arabic string table, NFR-18)
- Tests: Python in `server/tests/` mirroring the package; frontend co-located `*.test.tsx` beside components; named suites that acceptance criteria point at: `test_description_sanitizer_xss_fixtures`, `test_book_page_fold_contract_360x640`

**File structure:** media on disk is per-book and versioned — `/media/books/{book_id}/cover-front.{hash}.webp`, `/media/books/{book_id}/summary.{hash}.pdf` — the hash is the cache-buster, never a query string

### Format Patterns

**API response formats:**

- Success: the resource directly (FastAPI style) — no `{data: ...}` wrapper
- Error: one envelope everywhere — `{"code": "file_too_large", "fields": [...], "message_ar": "الملف أكبر من 15 ميغابايت…"}`; HTTP status codes carry the class, the envelope carries the specifics

**Data formats:**

- Dates/times: ISO 8601 strings in JSON, UTC in the database, Arabic-localized rendering in the UI; the shop's timezone (Africa/Casablanca) and working hours live in config — the 4-working-hour stale flag reads them, never hardcodes them
- Money: integer centimes in the database and API (7000 = 70.00 د.م.); the PriceTag renders the display format; no floats anywhere near money
- IDs: opaque integer PKs internally; slugs are the public identity in URLs (`/books/{slug}`), exactly one canonical URL per book (FR-16's single-hop rule)

### Communication Patterns

**Event grammar (both log tables, one convention):**

- `change_log`: past-tense events — `edition_published`, `stock_changed`, `order_contacted`, `user_created`; payload: flat JSON + `actor_id` + `occurred_at`; never embedded objects, never silent mutations (if it changed, it's logged — the FR-32 shelf and R3 Radar read this table)
- `analytics_events`: same grammar — `contact_tap`, `qr_scan`, `campaign_landing` — no PII fields ever

**State management:**

- Zustand: immutable `set()` updates, selectors for reads, actions defined in the store; the cart store is the only client state that persists; server state (ledger, admin lists) flows through router loaders or explicit fetch hooks — never duplicated into Zustand

### Process Patterns

**Error handling:**

- Server: global exception handlers produce the envelope + OTel `error` log; nothing above `warning` is ever silent
- Frontend: one error boundary per route; user-facing messages come from the Arabic string tables; a component never renders a raw API code
- The UX spec's rules govern the visible behavior: errors state cause and next step, `role="alert"`, fields preserved, submit never disabled

**Loading states:**

- Public pages: none — everything above the fold is prerendered (NFR-16); a spinner on a prerendered page is a bug
- Admin lists: skeletons matching final geometry; the ledger's 30 s poll updates in place, never flashes a loading state over existing rows

### Enforcement Guidelines

**All AI agents MUST:**

- Use `snake_case` JSON everywhere — a `camelCase` field in a payload or type is a review-blocking bug
- Route every mutation through its service, which writes `change_log` with `actor_id` — a mutation without a change-log row is a bug
- Use tokens for every visual value (UX rule, restated as architecture law)
- Keep Arabic strings in the component's `strings.ts` — an inline literal is a bug
- Use logical properties only — a physical-direction utility is a bug
- Keep money in integer centimes — a float near money is a bug

**Verification:** ruff + eslint naming rules make casing mechanical; the blocking review checklist = the UX spec's 8 items + casing + string tables + actor attribution + budgets; violations are fixed in the same PR, not tracked as debt. Pattern updates happen here, in this document, in one place.

### Pattern Examples

**Good:**

```ts
// cartStore — one domain, persisted, versioned
export const useCartStore = create<CartState>()(
  persist((set, get) => ({
    items: [],
    add: (book_id, qty) => set(s => ({ items: upsert(s.items, book_id, qty) })),
  }), { name: 'dalfk-cart', version: 2, migrate })
);
```

```python
# every mutation: service → change_log with actor
def set_stock_state(book_id, state, actor_id):
    books.update_state(book_id, state)
    change_log.append("stock_changed", book_id, actor_id,
                      {"from": old, "to": state})
```

**Anti-patterns:**

- `userId` in a payload (casing bug) · `total: 70.0` (money float) · `ml-4` in a component (physical direction) · «اطلب الآن» inline in JSX (missing string table) · a stock change without a `change_log` row (unattributed mutation) · a spinner above the fold on a public page (prerendered page, no loading state exists)

## Project Structure & Boundaries

The repo has four deployable units and two runtime **planes**. The units: `apps/web` (prerendered output), `apps/admin` (SPA bundle), `server` (the API — the only writer of data), `deploy` (everything ops). The planes: the **content plane** (catalog mutations → change log → builder → static volume → Caddy serves visitors) and the **conversation plane** (orders → ledger → notifications → staff). They share exactly one thing: the database.

### Complete Project Directory Structure

```
dalfk-ng/
├── README.md
├── package.json                      # pnpm workspace root
├── pnpm-workspace.yaml               # apps/*, packages/*
├── .env.example                      # documents every compose variable, no secrets
├── .gitignore
├── .github/
│   └── workflows/
│       ├── ci.yml                     # lint → typecheck → tests → build → BLOCKING budgets
│       └── deploy.yml                 # GHCR push + Ansible deploy on main
├── apps/
│   ├── web/                          # create-react-router — prerendered public site
│   │   ├── react-router.config.ts    # ssr:false, prerender(paths), build-target floor
│   │   ├── vite.config.ts            # @tailwindcss/vite + ui package alias
│   │   ├── app/
│   │   │   ├── root.tsx              # <html lang="ar" dir="rtl">, fonts, skip link
│   │   │   ├── routes.ts
│   │   │   ├── routes/
│   │   │   │   ├── index.tsx          # home + WhatsNewShelf (FR-32)
│   │   │   │   ├── books.$slug.tsx    # THE FR-2 contract page
│   │   │   │   ├── authors.$slug.tsx # FR-5
│   │   │   │   ├── categories.$slug.tsx
│   │   │   │   ├── search.tsx         # dynamic results over /api/search (FR-6)
│   │   │   │   └── pages.$.tsx         # about; gulf (R2); publish-with-us (R3)
│   │   │   ├── components/pages/      # four-tier composition, jacket viewer trigger
│   │   │   └── lib/                   # loader API client + analytics beacon
│   │   └── tests/                     # fold-contract suite (360×640, no-JS crawl)
│   ├── admin/                        # create-vite react-ts — client-rendered SPA
│   │   ├── vite.config.ts            # base '/admin/', dev proxy /api
│   │   └── src/
│   │       ├── main.tsx
│   │       ├── router.tsx            # react-router declarative
│   │       ├── routes/               # login (TOTP), ledger, book editor, clone,
│   │       │                          # users (manager flag), stats, ingest jobs, settings
│   │       ├── stores/               # ledgerStore — server state via loaders/hooks
│   │       └── lib/api.ts
├── packages/
│   └── ui/                           # design system — shared by web + admin
│       └── src/
│           ├── tokens/               # @theme CSS (brand scale, ink/paper, stock
│           │                          # semantics, type scale) + tokens.ts
│           ├── primitives/           # thin headless wrappers (Radix Dialog/Toast,
│           │                          # React Aria fields) — behavior only
│           └── components/            # the 20 custom components, each with
│                                      # PascalCase.tsx + strings.ts (Arabic table)
├── server/
│   ├── pyproject.toml                # uv-managed
│   ├── alembic.ini + alembic/versions/
│   ├── app/
│   │   ├── main.py                   # app factory, static mounts, OTel, scheduler
│   │   ├── config.py                 # pydantic-settings
│   │   ├── db.py                     # engine: WAL, busy_timeout, naming conventions
│   │   ├── models/                   # declarative: books, editions, authors,
│   │   │                              # staff_accounts, orders, change_log,
│   │   │                              # analytics_events, ingest_jobs
│   │   ├── schemas/                  # Pydantic v2, snake_case only
│   │   ├── routers/
│   │   │   ├── public.py             # /api/search · /api/orders · /api/events
│   │   │   ├── build.py              # /api/internal/* read-only for loaders
│   │   │   └── admin.py              # session-gated CRUD, clone, ingest, ledger
│   │   ├── services/
│   │   │   ├── catalog.py            # publish, stock, clone → change_log(actor)
│   │   │   ├── media/               # runner + validate + images(Pillow)
│   │   │   │                          # + pdfs(pikepdf + Ghostscript)
│   │   │   ├── search.py            # FTS5 + Arabic normalization
│   │   │   ├── orders.py             # server-computed totals, transitions
│   │   │   ├── notify.py             # ntfy + SMTP through the jobs table
│   │   │   ├── prerender.py          # debounced builder trigger
│   │   │   ├── retention.py          # 24-month anonymization (APScheduler)
│   │   │   └── accounts.py           # TOTP, sessions, user management
│   │   └── repositories/             # SQLAlchemy only — no business rules
│   ├── migration/                    # legacy Django dump import
│   │   ├── import_legacy.py          # dry-run report, reconciliation (FR-14/15)
│   │   └── redirects_map.py           # 301 map generation + validation (FR-16)
│   └── tests/                        # xss fixtures · watermark audit ·
│                                      # change_log actor · search normalization
├── deploy/
│   ├── compose.yaml                  # app · caddy · builder · vm · vl · grafana · ntfy
│   ├── compose.dev.yaml              # local prod-like
│   ├── Caddyfile                     # auto-TLS, headers, media long-cache, noindex
│   ├── Dockerfile                    # multi-stage: node build → uv python runtime
│   ├── builder/Dockerfile           # Node image running react-router build
│   ├── ansible/                      # site.yml + roles: droplet, hardening, docker,
│   │                                  # stack, restore
│   ├── scripts/
│   │   ├── backup.sh · sync_onedrive.sh · restore.sh
│   │   ├── deploy.sh                 # thin owner wrapper
│   │   └── cutover.sh               # J-9 runbook steps
│   └── grafana/                      # dashboards + alert rules (error rate, latency,
│                                      # backup health → ntfy)
├── (runtime volumes, not in git)
    ├── data/                         # SQLite, telemetry, web-static (builder output)
    └── media/                         # books/{id}/{hash}-versioned assets
```

### Architectural Boundaries

**API boundaries — three, each with different trust:**

- `/api/*` public — rate-limited, honeypot on orders, no session (search FR-6, order submit FR-18, event beacon)
- `/api/internal/*` build — read-only catalog access for prerender loaders; compose-network-only, never exposed by Caddy
- `/api/admin/*` admin — session-gated (`SameSite=Strict` cookie); every mutation carries the actor

**Component boundaries:**

- `packages/ui` never imports from `apps/*`; apps never import from each other; primitives stay headless; the 20 components own their strings
- Web reads server data two ways only: build-time loaders (HTTP to the internal API) and runtime fetch for dynamic surfaces (search, cart totals validation)
- The cart is the only persisted client state; admin server state flows through loaders/hooks, never copied into Zustand

**Service boundaries:**

- Routers are thin; services own business rules and every `change_log` write; repositories own SQL and nothing else; services never import routers
- The ingest pipeline (`services/media/`) is the only writer of the media volume; the migration pipeline routes through it (watermark invariant)

**Data boundaries:**

- One writer: the FastAPI process. The builder reads via the internal API, never the file. Alembic is the only schema mutator. Media paths are hash-versioned; nothing mutates an existing asset — new hash, new row, old row retired (the change log notes it)

### Requirements to Structure Mapping

| Requirement group | Lives in |
|---|---|
| R1 public catalog (FR-1..8, 32) | `apps/web/app/routes/*` · `packages/ui/components` · `server/app/routers/{build,public}.py` · `services/catalog.py` |
| R1 admin (FR-9..13) | `apps/admin/src/routes/*` · `routers/admin.py` · `services/{catalog,accounts,media}` |
| R1 migration (FR-14..16) | `server/migration/*` · `deploy/scripts/cutover.sh` |
| R2 orders (FR-17..25) | `packages/ui` (CartSheet, OrderCard, OrderQuickAddRow) · `apps/admin` ledger routes · `services/{orders,notify}.py` |
| R3 moat (FR-26..31) | slots: `services/search.py` (OCR index) · `apps/web` radar/campaign routes · `notify.py` · QR generation script |

**Cross-cutting concerns:** auth → `services/accounts.py` + router middleware · observability → `main.py` (OTel) + `deploy/grafana/` · performance gates → `.github/workflows/ci.yml` · strings → every component's `strings.ts` · attribution → `change_log.actor` written by every service · retention → `services/retention.py` + cron scripts

### Integration Points

**Internal:** publish/stock event → `change_log` → `prerender.py` (debounced) → builder container → `data/web-static` → Caddy. Order → `orders.py` (server total) → `notify.py` → ntfy topic + SMTP. Ledger poll (30 s) → admin route.

**External (deliberately few):** DigitalOcean API (Ansible provisioning only) · OneDrive via rclone (backup sync, documented retention) · the free external uptime prober (public URL only) · Let's Encrypt via Caddy (automatic, NFR-9) · no third-party client-side services anywhere.

**Data flow (the whole system in two lines):** staff mutation → service (+ actor) → change log → builder → static page → visitor. Visitor order → server total → ledger → three-channel parrot → staff taps.

### Development Workflow Integration

**Dev:** `pnpm dev` in `apps/web` (RRv7 dev server, `/api` proxied) + `apps/admin` (Vite) + `uv run uvicorn --reload` in `server/`; `deploy/compose.dev.yaml` for prod-like local runs.

**Build:** CI runs the full gate chain; the Docker image bakes both frontend builds; the builder container produces `web-static` on the droplet against the live DB (first prerender at deploy, then on events).

**Deploy:** merge to `main` → gates → GHCR → Ansible: `alembic upgrade head`, stack up, seed-restore if fresh. `deploy.sh` = the same thing by hand.

## Architecture Validation Results

### Coherence Validation ✅

**Decision compatibility:** the stack composes without contradiction — RRv7 `ssr:false` + prerender over the FastAPI internal API; SQLite WAL with one writer service; Tailwind v4's Vite plugin inside the RRv7 toolchain; RRv7's documented browser floor (Chrome 71/iOS 12.2) covers the pdf.js 2.16 legacy target; VictoriaMetrics/VictoriaLogs ingest OTLP natively (no collector needed); Caddy serves every static surface the builder emits. **Pattern consistency:** snake_case spans DB → API → TS → storage; the event grammar spans both log tables; enforcement rules echo the UX spec's blocking checklist. **Structure alignment:** four deployable units, two planes, one database; boundaries make every decision's home unambiguous.

**One accepted nuance, recorded:** FR-12 freshness — a stock change reaches public pages within the rebuild window (~1–3 min at catalog size). Public pages never lie; they can be 1–3 minutes old. Pull-forward trigger: targeted regeneration of affected pages if tighter freshness is ever wanted.

**One refinement adopted:** ingest pool workers return results; the runner (parent) alone writes job status — WAL discipline stays one-writer-in-practice.

### Requirements Coverage Validation ✅

**Functional:** all 32 FRs trace to decisions — R1 public (FR-1..8, 32) to the web routes + design system + catalog service; R1 admin (FR-9..13) to the admin SPA + accounts/media services (with the owner's FR-13 supersession flagged); R1 migration (FR-14..16) to the migration module + cutover runbook; R2 (FR-17..25) to cart store, orders service, ledger, ntfy/SMTP parrot (channel delta flagged); R3 (FR-26..31) to recorded slots — the Restock Radar reads the same change log, QR posters use the `qrcode` library server-side + tagged URLs, FR-27 renders post text + image for manual publishing (free, no API), search-inside keeps raw text server-side per the fixed constraint.

**Non-functional:** NFR-1/2/3 blocking gates; NFR-4/5 validated by the pre-launch load test (named CI/launch task); NFR-6 prober + on-box plane; NFR-7 backup scripts + weekly restore test; NFR-8 watermark invariant **+ monthly 5% audit job added** (`services/media/audit.py`); NFR-9 Caddy; NFR-10 content-sniffing ingest; NFR-11 parrot within 60 s; NFR-12/13 admin flows + Zero-Nephew wrappers; NFR-14/15 Playwright + axe-core + Lighthouse + manual device pass; NFR-16 no-JS crawl suite; NFR-17 retention + one-action deletion + backup propagation; NFR-18 strings + RTL invariants.

**Domain:** DR-1 enforced at ingest + audited; DR-2 nothing in the architecture produces text; DR-3 **CNDP pre-R2 declaration added to the launch runbook**; DR-4 the confirmation promise + honest stock; DR-5/6 RTL + archive framing.

### Implementation Readiness Validation ✅

Decisions documented with verified versions; nine conflict-point categories settled with examples and anti-patterns; the tree is complete and specific down to route and service files; boundaries are enforceable by import rules and lint.

### Gap Analysis Results

Critical: none open. Important (all resolved in this validation): jobs-table writer discipline (refined); NFR-8 audit job (added); Playwright CI tooling (named); CNDP runbook item (added); FR-12 freshness trigger (recorded); FR-27 free-flywheel shape (recorded). Nice-to-have (deferred, deliberate): targeted regeneration, SSE ledger, hosted-Grafana fallback, Cloudflare — each with its pull-forward trigger in the decision text.

### Architecture Completeness Checklist

**✅ Requirements Analysis** — context analyzed · scale assessed · constraints identified · cross-cutting concerns mapped
**✅ Architectural Decisions** — critical decisions with versions · stack specified · integration patterns defined · performance addressed
**✅ Implementation Patterns** — naming · structure · communication · process, with examples and enforcement
**✅ Project Structure** — complete tree · boundaries · integration points · requirement mapping

### Architecture Readiness Assessment

**Overall status:** READY FOR IMPLEMENTATION. **Confidence: high** — the constraint-dense parts (FR-2 fold, prerendering, watermarking, migration, ops) each carry an explicit mechanism and a named verification.

**Key strengths:** one-writer data discipline with an attributed change log; the performance budget as mechanical law; a zero-MAD operating posture (droplet cost only); every owner correction folded in with its PRD delta flagged.

**Areas for future enhancement:** the deferred list above, each with its trigger — nothing deferred is load-bearing for R1.

### Implementation Handoff

**AI agents:** follow decisions exactly as documented; implement patterns consistently; respect boundaries; this document is the authority for architectural questions. Sequencing follows the PRD's release gates: R1's success criteria precede R2 work; R3 slots stay behind their pilots.

**First implementation priority:** repository initialization via the starter commands (the first implementation story), then the dependency-ordered sequence in Decision Impact Analysis.
