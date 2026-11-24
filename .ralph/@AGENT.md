# Agent Build Instructions

## Project Setup
This is a pnpm workspace + uv-managed Python monorepo. The scaffold is created by
Story 1.1; commands below assume `apps/web`, `apps/admin`, `packages/ui`, `server/`.

```bash
pnpm install                          # JS workspace (pnpm 10 via corepack)
uv sync --directory server            # Python server (server/)
cp .env.example .env                  # then set DALFK_SECRET_KEY
```

`uv sync` is run with `--directory server` because the uv project lives in
`server/`, not at the repo root.

## Running Tests
```bash
npx vitest run
```

## Build Commands
```bash
npx tsc
```

## Development Server
```bash
npm run dev
```

## Database (Story 1.2 onward)
```bash
uv run --directory server alembic upgrade head   # schema is Alembic-owned
uv run --directory server python -m app.seed     # idempotent dev catalog
```
Both need `DALFK_DATABASE_URL` and `DALFK_SECRET_KEY` in the environment
(or `.env`). The seed loads 50 books, 12 categories, 14 authors, edition
chains and all three stock states; re-running it is a no-op.

`app/db.py` owns the single `MetaData` naming convention (plural snake_case
tables, `<singular>_id` FKs, `ix_<table>_<column>` indexes, adjective
booleans). `change_log` and `analytics_events` are append-only; every catalog
mutation in `app/services/catalog.py` writes a past-tense log row in the same
transaction (seed/automation = `actor_kind: system`).

The prod-like local stack is `docker compose -f deploy/compose.dev.yaml up --build`
(https on :8443 with Caddy's internal CA). The server fails fast if
`DALFK_DATABASE_URL` or `DALFK_SECRET_KEY` is missing.

## Media Ingest (Story 1.3)

`app/services/media/` owns every write to the served media volume. Uploads are
staged under `DALFK_INGEST_STAGING_ROOT` (never inside `DALFK_MEDIA_ROOT`),
queued in `ingest_jobs`, and processed by the in-process runner; only the
runner changes job status. The tests generate synthetic covers/PDFs and need no
external services.

- `uv run --directory server pytest tests/test_media_*.py` — pipeline suites.
- Images: JPEG/PNG/WebP ≤ 15 MB → metadata-stripped → 360/640/1024 WebP +
  1200px JPEG → seal watermark → hash-versioned store.
- PDFs: ≤ 50 MB → pikepdf parse → Ghostscript `/ebook` downsample (installed in
  `deploy/Dockerfile`; skipped with a recorded note when absent) → per-page seal
  → linearize → hash-versioned store.
- The monthly 5% audit runs through APScheduler at 03:30 Africa/Casablanca on
  day 1 and logs to `change_log` (`media_audit_completed`).
- `tests/test_media_boundary.py` is the architecture guard: it fails if any
  module outside `storage.py`/`pdfs.py` writes files or a route touches the
  media root directly.

If Ghostscript is not on the host, PDF ingest still succeeds and records
`ghostscript_note: ghostscript_missing`; the container image always has it.

## Design System (Story 1.4)

`packages/ui` is the single source of truth for the visual language; the public
site compiles against it and the admin imports the same tokens.

- **Tokens** — `packages/ui/src/tokens/theme.css` is the only place a colour hex
  or type size may live (Tailwind v4 `@theme`). Brand 50…900 is sampled from the
  seal `#BE1348`; `frame` is decorative-only and documented as such. Contrast is
  re-measured by `contrast.test.ts` (brand-500 6.22:1, ink 17.40:1, stock ≥ 5.02:1).
- **Type** — `packages/ui/src/tokens/fonts.css` declares four self-hosted Noto
  Arabic WOFF2 subsets in `apps/web/public/fonts/` (OFL, `OFL.txt` alongside).
  Preload set: Naskh 700 + Sans 600 — measured **26,704 B (26.1 KB) of the 45 KB
  sub-budget**; Naskh 400 / Sans 400 arrive via `font-display: swap`.
  Rebuild only if the glyph set grows:
  `uv run --with fonttools --with brotli python apps/web/scripts/subset-fonts.py`.
  The Google Arabic subsets exclude ASCII letters/digits, so Latin metadata and
  prices fall through to the Latin companion stacks by design.
- **Root layout** — `apps/web/app/shell.tsx` (`DocumentShell`) renders
  `<html lang="ar" dir="rtl">` and a skip link as the first focusable element;
  `root.tsx` wires routes/scripts and the font preloads from `app/fonts.ts`.
- **Component kit** — RecordBlock, StockChip, AttributionLine, PriceTag, Seal,
  EditionPassport, BookCard, ThumbBar live in `packages/ui/src/components/`.
  Every directory carries a co-located `strings.ts`; no Arabic literal is
  allowed in component TSX. Export from `@dalfk/ui`.
- **Blocking checks** — `pnpm lint` runs `check-ui-contracts.mjs` (hex in
  components, inline Arabic in component TSX, physical-direction utilities,
  missing strings tables) and `check-font-budget.mjs` (45 KB). Tailwind must be
  told to scan the workspace package: both apps' CSS carry
  `@source "../../../packages/ui/src"`.

## Catalog Builder & Public Listings (Story 1.5)

The public site is prerendered by a long-running **builder** container; Caddy's
`file_server` serves the resulting static volume (server of record). FastAPI is
API + admin only.

- **Internal API** — `server/app/routers/internal.py` exposes read-only
  `GET /api/internal/{catalog,categories,authors,books,sitemap,whats-new,rebuild-state}`.
  Caddy answers `/api/internal/*` with 404 before the `/api` proxy rule; a
  shared `DALFK_INTERNAL_API_TOKEN` (header `X-Internal-Token`) is the second
  fence. Listing queries live once in `server/app/services/listing.py` — the
  builder never runs SQL.
- **URLs** — pagination and stock filters are path segments so every view is a
  static file: `/catalog/page/2`, `/catalog/stock/available/page/2`,
  `/categories/{slug}/stock/on-order`, `/authors/{slug}/page/2`. Filters
  canonicalise to the unfiltered page; `sitemap.xml` lists canonical URLs only.
- **Public pages** — catalog/category/author listings share
  `apps/web/app/components/listing-view.tsx`: 24/page, 2-up @360 / 3-up @640
  (24px gutters) / 4-up @1024+ inside 1200px, dated honest empty states, plain
  anchor pagination (complete with JS disabled). `BookCard` carries the stock
  chip, fixed price and edition badge.
- **Build config** — `apps/web/react-router.config.ts` fetches
  `/api/internal/sitemap` at build time for `prerender.paths` (concurrency 4).
  `ssr: false` means loaders only run during the build; client navigation uses
  the emitted `.data` files.
- **Secrets/origins** — `DALFK_INTERNAL_API_TOKEN` must match between app and
  builder; `DALFK_PUBLIC_ORIGIN` feeds canonicals, OG tags and the sitemap.
- **Caching** — `/assets/*` is immutable for a year (content-hashed); HTML and
  `.data` carry `max-age=60, must-revalidate` plus Caddy's ETag. A publish or
  stock change appears within the debounce + build window (20 s quiet / 120 s
  cap / ~2 s build at seed size).

Builder behaviour (`deploy/builder/builder.mjs`): immediate prerender on start,
then poll `rebuild-state` every 10 s, debounce bursts, defer while
`ingestActive` (up to 15 min), run `pnpm --filter web build`, and sync into
`/srv/web-static` (stale files pruned; `.build-info.json` records the revision).

Local full-catalog build (needs the API and a seeded DB):

```bash
uv run --directory server python -m app.seed
uv run --directory server uvicorn app.main:app --port 8000 &
DALFK_INTERNAL_API_URL=http://127.0.0.1:8000 pnpm --filter web build
```

`pnpm build` at the repo root therefore requires a reachable API; the compose
stack (`docker compose -f deploy/compose.dev.yaml up --build`) provides it.

## Book Pages (Story 1.6)

- **Internal API** — `GET /api/internal/books/{slug}` returns the nine FR-2
  fields plus Edition Passport truth (`passportState`, `archiveYear`,
  `successor`). Only published editions are public; a draft slug is a 404.
  `sitemap_paths` lists every published edition (current + archive), which is
  what makes the builder emit `/books/{slug}` for each one.
- **Page** — `apps/web/app/routes/book.tsx` renders
  `components/book-page-view.tsx` (Direction 1). The nine fields carry
  `data-fr2-field` hooks in one DOM order; the 360×640 fold contract is
  covered by `server/tests/test_internal_api.py` (data) and
  `apps/web/tests/book-page-fold-contract.test.tsx` (markup/states). The
  action bar is fixed below `md`, a sticky rail from `md`, and is the order
  path (shop `tel:` + WhatsApp tap-to-chat; no payment surface).
- **Edition truth** — current → «الطبعة الحالية»; superseded → «غير محدّثة» +
  one-hop successor + dated archive line; missing relation → archive line with
  no anchor; current out-of-print → no badge, stock chip carries the state.
- **Print** — `app.css` hides site chrome/breadcrumb/thumb bar and renders
  `.book-passport` as a black-on-white bordered record.

## Look Inside (Story 1.7)

- **Description** — `app/services/description.py` sanitizes the WYSIWYG body with
  `nh3` against the exact allow-list (`p ul ol li strong em br a[href]`),
  http/https/mailto/tel URL schemes, and `rel="noopener noreferrer"`. Plain text
  becomes one `<p>`; an emptied description returns `None` so the panel is
  omitted. `tests/test_description_sanitizer.py` is the XSS-fixture suite
  (`test_description_sanitizer_xss_fixtures`).
- **Inspection assets** — the book payload carries `jacketShots` (front/back at
  the 1024 variant), `summaryUrl` (the already-watermarked PDF) and
  `descriptionHtml`. No summary asset means no look-inside action anywhere.
- **Overlays** — `JacketPairViewer` and `SummaryReader` are native modal
  `<dialog>`s using `use-modal-dialog.ts` for focus/scroll restoration; both
  carry `role="dialog"` and `aria-modal`. The reader loads the pinned
  `pdfjs-dist@2.16.105` inside a same-origin sandboxed iframe.
- **pdf.js assets** — `apps/web/scripts/copy-pdfjs.mjs` runs from `predev` /
  `prebuild` and copies `pdf.min.js` + `pdf.worker.min.js` to the git-ignored
  `public/pdfjs/`. `public/summary-viewer.html` renders page 1 and posts
  ready/error messages; a failing HEAD check shows the Arabic error + phone.
- **CSP** — `deploy/Caddyfile` allows same-origin frames (`frame-ancestors
  'self'; frame-src 'self'`), `worker-src 'self' blob:` and `blob:` images so
  the embedded legacy viewer can run. The viewer page also carries the same
  policy as a meta fallback.

Re-run the standout checks:

```bash
uv run --directory server pytest tests/test_internal_api.py
pnpm --filter web test
```

## Author Pages & Share Surfaces (Story 1.8)

- **Author pages** — every author in the catalog has a canonical page, even
  before a first work (FR-5); the sitemap no longer skips zero-work authors.
  `BookCardPayload.editions` carries each work's published edition history and
  `BookGrid` renders the strip only with `showEditions` (author pages), so the
  catalog grid stays quiet.
- **Head** — `apps/web/app/lib/seo.ts` emits canonical + OG + Twitter meta and
  schema.org JSON-LD (`Book` with `bookEdition`/`datePublished`/`isbn`/`offers`;
  `Person` for authors). Descriptions come from the server's plain-text
  `descriptionExcerpt`, never raw WYSIWYG.
- **Share image** — `_og_image_url` derives the pipeline's 1200px JPEG sibling
  (`cover-front.{hash}.jpg`) — WhatsApp-safe; `/share-fallback.jpg` (the seal
  on paper) covers works/authors without media.
- **Favicon** — `public/favicon.svg` is the seal mark, linked from the root.
- **Checks** — `server/tests/test_internal_api.py` covers edition strips,
  author share images, zero-work authors and excerpts;
  `apps/web/tests/author-page.test.tsx` covers the no-JS page and share head.

## Legal-Structure Search (Story 1.9)

- **Data** — `books.legal_role` (`code` / `commentary` / `doctrine`) is the
  facet; the seed assigns it per work. Migration `9a1c2d3e4f50` also creates
  the FTS5 table `search_books` and `search_index_meta`.
- **Index/query** — `app/services/search.py` normalizes Arabic once at index
  time and once per query (tashkeel/tatweel stripped, alef forms and ى/ة
  folded, punctuation flattened) and stores title/authors/category/description
  in FTS5 (`unicode61 remove_diacritics 2`). Queries are quoted phrases, so the
  v1 contract is exact-match and no FTS operator reaches SQL. The index
  rebuilds lazily when `change_log` moves past `search_index_meta`.
- **API** — `GET /api/search?q=…` returns role groups with counts, current
  edition cards and three suggested categories. 60 req/min/IP is enforced by
  the in-process sliding window (`X-Forwarded-For` last hop) with a 429 and an
  Arabic message — never a CAPTCHA.
- **Page** — `/search` is prerendered with a real form/prompt; `clientLoader`
  (hydrate) performs the runtime request, so `?q=` is shareable and the header
  `<details>` search expands full-width on mobile without reflowing the book
  page’s fold contract. The page lives in the sitemap.
- **Load test** — the NFR-5 100-concurrent/p95 ≤ 1 s run stays an Epic 4
  launch-checklist measurement; seed-scale searches are covered in
  `server/tests/test_search.py`.



## Search Autocomplete (Story 1.16)

`GET /api/suggest?q=…` returns the top **5 books + 3 authors** for the typed
text, using the same `normalize_arabic` folding as search (tashkeel/tatweel
stripped, alef/ى/ة folded, punctuation flattened).

- **Books** — the existing FTS5 index with a safe prefix query
  (`title:<token>*` for every normalized token, ANDed). No FTS operator can
  reach SQL; prefix matching is what makes «قانون الشغ» suggest «قانون الشغل».
- **Authors** — a small in-process scan over the 989 author rows with the same
  normalization; prefix matches rank before word-prefix before mid-name.
  **No second index exists to drift.**
- **Limits** — its own `SlidingWindowLimiter(limit=300)` on
  `app.state.suggest_rate_limiter`; `/api/search` keeps 60. Exceeding the
  window is a 429 with the Arabic «اقتراحات كثيرة…» and `Retry-After`.
- **Measured** — seed-scale p95 2.65 ms over HTTP (200 requests, warm index);
  the test asserts the 100 ms p95 budget.
- **Combobox** — `apps/web/app/components/search-combobox.tsx` is shared by
  the header `<details>` field and the search page form. It is a
  `role="combobox"` input with `aria-expanded`, `aria-controls`,
  `aria-autocomplete="list"`, `aria-activedescendant`, and a `role="listbox"`;
  ArrowUp/Down move the active option, Enter opens it, Escape closes and the
  input keeps focus. Options never take focus (`mousedown` prevented).
- **Request discipline** — typing is debounced 250 ms; every query change
  aborts the previous `AbortController`, and a late response is ignored. The
  E2E suite delays a stale response and proves it cannot overwrite the list.
- **Destinations** — a book option opens `/books/{slug}`, an author option
  `/authors/{slug}`; Enter with no active option submits the surrounding GET
  to `/search?q=…`, which still works with JavaScript disabled.
- **Tests** — `server/tests/test_suggest.py` (shape, normalization, budget,
  300/min window) and `apps/web/tests/e2e/search-suggest.spec.ts` (keyboard,
  tap, Escape/focus, abort, debounce, header). 2026-11-23: 236 Playwright tests
  pass; Lighthouse remains 100 / LCP ≤ 1.36 s; compose-smoke 19 s.

## The About Page & Brand Media (Story 1.17)

`/about` is the company's own trust surface, carrying the legacy
`daralafak.com/about` copy verbatim (founded 1990; رؤيتنا، رسالتنا، خدماتنا،
قيمنا) in the initial HTML. The legacy URL needs no redirect at cutover.

- **Page** — `apps/web/app/routes/about.tsx` renders `AboutPageView`; copy lives
  in `about.strings.ts`. One `h1`, `h2` sections with `aria-labelledby`, logical
  spacing utilities, no client JavaScript, no new fonts.
- **Chrome** — `public-layout.tsx` exports `PublicHeader`/`PublicFooter`; both
  carry the «عن الدار» link beside الكتب/الفئات/المؤلفون, so the page is one tap
  from every public surface.
- **SEO** — `listing.sitemap_paths` appends `/about`, so the builder prerenders
  it and `sitemap.xml` lists it. `shareMeta` emits the canonical `/about`, an
  Arabic title/description and the brand photo's WhatsApp-safe JPEG sibling.
- **Brand photo** — the legacy books photo is site-owned, not a cover:
  `MediaKind.BRAND_PHOTO` plus the `site_assets` keyed row. It enters the **one**
  pipeline (validation, metadata strip, resize, hash-versioned
  `/media/brand/{key}.{hash}.webp`, reopened verify); only the seal is skipped by
  kind. `change_log.media_ingested` carries `site_asset_key` and
  `watermark_applied: false`. The monthly audit checks existence/decodability.
- **Migration** — `server/migration/assets/brand_on_books.jpg` is the committed
  legacy source (Lesson E). Dry-run is the default; `--apply` writes the row:

  ```bash
  uv run --directory server python -m migration.import_brand_media
  uv run --directory server python -m migration.import_brand_media --apply
  ```

  Idempotent (`already-present`); `--force` re-ingests a changed source. The
  compose-smoke seed and the cutover `media` step run `--apply`, and CI runs it
  before the prerender so `/about` is complete in the gate build.
- **Gate evidence** — 2026-11-23: axe 96 routes pass (incl. `/about`), no-JS
  crawl passes, Lighthouse `/about` score 100 / LCP 1053 ms / 516 kB.

## The What's-New Shelf (Story 1.10)

- **Server** — `listing.whats_new` reads `change_log` for `edition_published`
  and `stock_changed`→`available`, keeps only the last 30 days, one newest
  entry per book, and attaches each book's current public edition (today's
  honest stock). It is capped at 12 entries; `GET /api/internal/whats-new`
  serves the home loader.
- **Home** — `components/whats-new-shelf.tsx` renders the dated entries
  newest-first in the catalog's 2/3/4-up grid, with the event label and a
  one-tap link to the book; the empty state is the exact
  «لا إصدارات جديدة في الثلاثين يومًا الأخيرة» plus a browse CTA.
- **Reachability** — every listing page carries an «إصدارات جديدة» link to
  `/#whats-new`, so the shelf is one tap from catalog/category/author pages.
- **Freshness** — the shelf is prerendered with the home page; a publish or
  restock lands in the same builder rebuild window as the rest of the catalog.



## Release Gates (Story 1.11)

The public release is blocked by mechanical gates, not review notes:

- **CI build** — `.github/workflows/ci.yml` now creates a temp SQLite DB,
  migrates + seeds, starts FastAPI on `127.0.0.1:8000`, and builds with
  `DALFK_INTERNAL_API_URL` set. Without the API the prerender cannot run.
- **Playwright** — `apps/web/playwright.config.ts` serves `build/client` with
  `scripts/serve-build.mjs` (no API needed at runtime). `test:e2e` runs:
  `a11y.spec.ts` (axe-core, every sitemap route, critical = fail),
  `fold.spec.ts` (all seeded book URLs × 360/400/640/1024/1280, same DOM
  order, no covered field), `no-js.spec.ts` (all seeded book URLs with
  JavaScript disabled),
  `reflow.spec.ts` (320 px + forced colors), `hydration.spec.ts` (route modules
  and the search client loader).
- **Lighthouse** — `scripts/lighthouse-gate.mjs` audits home, catalog and ten
  book pages on mobile simulation: score ≥ 90, LCP ≤ 2.5 s, ≤ 1 MB transfer.
  CI points `CHROME_PATH` at Playwright's Chromium; locally any Chromium-family
  binary works (`CHROME_PATH="/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"`).
- **Manual NFR-15 evidence** — `docs/accessibility-release-checklist.md` holds
  the three-device matrix, VoiceOver/TalkBack script, reflow/zoom/forced-colors
  checks, and the sign-off table. It is the recorded release artifact; the
  automated half lives in CI.
- **Unit split** — `pnpm --filter web test` excludes `tests/e2e/**` (Vitest);
  the Playwright suites are `test:e2e`.



## Infinite Scroll (Story 1.15)

Listings are complete without JavaScript and enhanced when hydrated. There is
no new API: the next page is the **existing prerendered `.data` payload**.

- **Component** — `apps/web/app/components/listing-view.tsx` renders a static
  body when outside a data router (`useInRouterContext` false) and an
  interactive body inside it. The interactive body observes a
  `[data-infinite-sentinel]`, calls `useFetcher().load(hrefForPage(next))`,
  appends the page's `listing.items` (deduped by slug), and updates the URL with
  `history.pushState(..., hrefForPage(page))`.
- **Feedback** — `[data-infinite-loading]` is an honest `role="status"`
  «جارٍ تحميل المزيد…»; a failed request shows an Arabic retry alert; the
  `[data-infinite-announcement]` polite live region says how many results were
  added. The sentinel is `aria-hidden` and focus is never stolen.
- **No-JS** — the full anchor pagination and every BookCard remain in the HTML.
  `Pagination` is never removed; `no-js.spec.ts` asserts the catalog's page 2/3
  links without JavaScript.
- **Back** — pushState entries preserve React Router's history state; the
  appended DOM stays mounted, so browser scroll restoration on Back works.
  `infinite-scroll.spec.ts` measures it (scroll restored, URL back on page 2).
- **Performance** — appended cards are below the initial four priority cards;
  the initial HTML grows by two empty nodes. Lighthouse 2026-11-23: 12 pages,
  score 100, LCP 1.05–1.36 s, 502–556 kB.
- **Tests** — `apps/web/tests/infinite-scroll.test.tsx` (static fallback) and
  `apps/web/tests/e2e/infinite-scroll.spec.ts` (append, loading, URL, live
  region, Back). Full Playwright suite: 230 passed.
- **Known gap (pre-existing)** — stock-filter URLs (`/catalog/stock/…`) are
  canonicalised out of the sitemap and are not in the prerender path set, so
  they have no `.data` payload to append. Story 1.15 covers catalog, category
  and author listings; splitting "prerender paths" from "sitemap paths" is the
  follow-up that would enable filtered infinite scroll.

## Observability & the Admin Stats Surface (Story 4.2)

One self-hosted plane, no SaaS. The app exports OTLP to VictoriaMetrics and
VictoriaLogs on the same VPS; Grafana reads both and alerts through ntfy + the
shop's mailbox.

- **Request log** — `app/observability.py`'s `RequestLogMiddleware` is pure
  ASGI and always on (`DALFK_REQUEST_LOG_ENABLED`). Every HTTP request emits one
  JSON line at `app.request` with `request_id`, `method`, `route`, `path`,
  `status`, `severity`, `latency_ms`, and `error_stack` for exceptions. It
  echoes `X-Request-ID` (validated, 8–64 `[A-Za-z0-9._-]`, generated otherwise)
  and keeps `/api/health` at DEBUG so probes cannot flood the log store. A
  logging filter tags every record with the active `request_id`.
- **OTLP** — `configure_observability` builds a `MeterProvider` (periodic OTLP
  HTTP reader) and a `LoggerProvider` (`LoggingHandler` on the root logger).
  Settings: `DALFK_OTEL_METRICS_ENDPOINT`, `DALFK_OTEL_LOGS_ENDPOINT`,
  `DALFK_OTEL_SERVICE_NAME`, `DALFK_OTEL_EXPORT_INTERVAL_SECONDS`. Empty
  endpoints mean local-only; `deploy/compose.yaml` points them at
  `http://victoriametrics:8428/opentelemetry/v1/metrics` and
  `http://victorialogs:9428/opentelemetry/v1/logs`. Export failures never block a
  request.
- **Metrics** — FastAPI instrumentation emits
  `http_server_request_duration_seconds_{count,bucket}` with
  `http_response_status_code`/`http_route`. Two observable gauges read the
  shop's own table: `dalfk.ingest.jobs{status}` (zeroes included) and
  `dalfk.ingest.oldest_pending_seconds`. A failed read logs a warning, never
  breaks the app.
- **Grafana** — `deploy/grafana/provisioning/` holds the datasources (UIDs
  `victoriametrics` / `victorialogs`), the dashboard provider + `dalfk-health`
  JSON (request rate, error rate, p95, ingest queue, severity-filtered logs),
  and the alert rules (error rate >5%/5m, p95 >1s/10m, backup >36h, ingest
  failures). The backup rule is `NoData = OK` until Story 4.3 emits
  `dalfk_backup_last_success_timestamp_seconds`.
- **Contact points** — `contact-points.yaml.j2` is rendered by the `stack` role
  after `ntfy-provision.sh` issues the token: one `dalfk-alerts` contact point
  with a webhook to `http://ntfy:80/orders` (Bearer token) and an email
  receiver. Ansible then `--force-recreate`s Grafana. `ALERT_EMAIL` defaults to
  `DALFK_SMTP_FROM`; Grafana's SMTP env comes from the shop's mailbox.
- **Admin stats** — `GET /api/admin/stats` (session-gated) reads
  `analytics_events` + `change_log` server-side and returns counts and last
  occurrence per event, never payloads/paths. The SPA route `/admin/stats`
  renders a calm Arabic-RTL table (no charts), maps known event names to Arabic
  labels, and shows honest empty states. Events from later epics appear with no
  schema change.
- **Tests** — `server/tests/test_observability.py` (log fields, 5xx stack,
  ID sanitization, OTLP endpoint wiring, ingest gauges),
  `server/tests/test_admin_stats.py` (auth, empty/attribution state, counts,
  no payload leak), `apps/admin/src/stats.test.tsx` (labels/empty state), and
  the Grafana contract assertions in `test_production_deploy.py`.

## Backups & One-Command Restore (Story 4.3)

The shop's data is copied through SQLite's **online backup API** — never a raw
`cp` of a live WAL file — carried with the media library in one archive, and
proven by a weekly restore test. The host cron (`deploy/scripts/backup.sh`) is
the only driver; `python -m app.backup` is the in-container command it calls.

```bash
# on the droplet, where cron calls them
/srv/dalfk/backup.sh daily      # archive + local rotation + rclone OneDrive
/srv/dalfk/backup.sh verify     # restore latest to scratch, reconcile, open 5 PDFs
/srv/dalfk/backup.sh status     # the owner's status JSON
/srv/dalfk/restore.sh /srv/dalfk/backups/backup-20261123T013000Z.tar.gz
```

- **Archive** — `backup-YYYYmmddTHHMMSSZ.tar.gz` holds `dalfk.db` (online-API
  snapshot), the `media/` tree and `manifest.json` (record counts + media file
  count). `app/services/backup.py::run_backup` rotates the last
  `DALFK_BACKUP_LOCAL_RETENTION_DAYS` (7) archives after a successful write.
- **Status** — `backup_root/status.json` is written atomically and is the only
  thing the admin screen and the Grafana gauge read. `lastBackup`,
  `lastRestoreTest`, `lastOffsiteSync`, `lastFailure` each carry an Arabic
  sentence; a failed run never raises into cron.
- **Verification** — `verify_latest_backup` extracts to scratch, compares the
  manifest counts with the restored database, and opens
  `DALFK_BACKUP_RESTORE_SAMPLE_SIZE` (5) random summary PDFs with pikepdf. A
  corrupt archive, a count mismatch or an unreadable PDF is an honest failure.
- **One-command restore** — `restore.sh` stops `app`/`builder`, runs
  `python -m app.backup restore … --yes`, starts serving and waits for
  `/api/health`. Archives with absolute or `..` members are refused; the live
  database is staged and swapped atomically (stale `-wal`/`-shm` removed).
- **Off-site** — `rclone copy` to the shop's OneDrive then
  `rclone delete --min-age 30d` (`DALFK_BACKUP_OFFSITE_RETENTION_DAYS`): a
  longer off-site history than the local week, with DR-3's age-out duty.
  `mark-offsite` records either leg's result on the owner's screen.
- **Cadence** — Ansible role `backup` installs rclone + cron before
  seed-restore: daily 02:30 and Sunday 03:00 (Africa/Casablanca) in
  `/etc/cron.d/dalfk-backup`, logs in `/var/log/dalfk/backup.log`.
- **Admin** — `/admin/backups` (`BackupView`) answers last successful backup,
  next run, last restore test and failures in Arabic. `GET
  /api/admin/backup-status` is session-gated and never reads an archive.
- **Grafana** — `register_backup_gauge` emits
  `dalfk.backup.last_success_timestamp_seconds` (→
  `dalfk_backup_last_success_timestamp_seconds`) from the status file; the
  Story-4.2 rule stays `NoData = OK` until the first backup exists.
- **Runbook** — `docs/runbooks/backup-restore.md` (bilingual) covers OneDrive
  setup, manual checks, the disaster command and retention (7 / 30 days).
- **Tests** — `tests/test_backup.py` (WAL snapshot, media, rotation,
  verification, corrupt/traversal refusals), `tests/test_admin_backup.py`
  (session gate, honest empty state, failure copy) and
  `tests/test_backup_deploy.py` (scripts/role/compose/gauge/runbook contract);
  `apps/admin/src/backups.test.tsx` covers the screen.

## Uptime Probe & Standing Production Checks (Story 4.4)

Two planes, one owner. The **external** free prober (UptimeRobot-class) watches
`https://<domain>/api/health` every **5 minutes** and alerts by **email + ntfy**;
Grafana stays the **on-box** plane for app faults (5xx rate, p95, stale backup,
ingest failures). A dead droplet cannot report its own death.

- **External setup** — `docs/runbooks/uptime-monitoring.md` (bilingual) names the
  monitor, the 5-minute interval, the email contact, the webhook to
  `https://<domain>/ntfy/uptime`, the public **status page** (also recorded in
  `DALFK_UPTIME_STATUS_URL`), and the monthly NFR-6 ≥ 99.5% evidence table.
- **ntfy ACL** — `ntfy-provision.sh` opens exactly one anonymous **write-only**
  topic, `uptime` (a free prober cannot send auth headers); a service-name
  outage payload carries no customer data (DR-3). The device user gets
  read-only on it, and `orders` stays read-write only for that user.
- **Host cadence** — the `checks` Ansible role installs `/srv/dalfk/checks.sh`
  beside the backup script and `/etc/cron.d/dalfk-checks`:
  - Monday 04:00 — weekly production Lighthouse on home, catalog and the first
    published book pages (NFR-1/2/3; PageSpeed Insights, mobile).
  - Daily 04:30 — external TLS grade, fired only when Caddy logged
    `certificate obtained` / `certificate renewed`; `DALFK_TLS_FORCE=1` overrides
    (NFR-9).
  - 1st 05:00 — pdf.js pin review (<code>2.16.x</code> vs the NFR-15 floor);
    advisory, a human runs the reference-device pass before any bump.
  Reports: `/var/lib/dalfk/reports/{lighthouse,tls,pin-review}-*.json`; log:
  `/var/log/dalfk/checks.log`.
- **CLI/service** — `python -m app.production_checks {lighthouse,tls,pin-review}`
  in the app container; the judgement lives in `app/services/monitoring.py`
  (score ≥ 90, LCP ≤ 2.5 s, ≤ 1 MB; TLS grade A/A+; semver lines).
  `DALFK_PSI_API_KEY` is optional; the sitemap supplies the top book URLs.
- **Launch record** — `deploy/scripts/cutover-checklist.md` lists the three
  cadences and the external monthly report as standing, for Story 4.6.
- **Tests** — `tests/test_monitoring.py` (budgets, grade ranking, pin review,
  sitemap discovery, fetch wiring) and `tests/test_uptime_ops.py`
  (script/role/cron/runbook/ntfy contract).

## Pre-Launch Load Tests (Story 4.5)

The launch gates are measured, not argued: p95 ≤ 200 ms for cached/prerendered
pages at 100 concurrent users (NFR-4), p95 ≤ 1 s for `/api/search` (NFR-5), and
the dangerous coincidence (large-summary ingest × full Node rebuild on 1 GB)
with zero OOM kills. Results attach to Story 4.6 as PASS/FAIL.

```bash
LOADTEST_BASE_URL=https://<rehearsal-host> ./deploy/scripts/loadtest.sh pages
LOADTEST_BASE_URL=https://<rehearsal-host> ./deploy/scripts/loadtest.sh search
LOADTEST_BASE_URL=https://<rehearsal-host> \
LOADTEST_TRIGGER_COMMAND='ssh root@<ip> /srv/dalfk/loadtest-trigger.sh' \
LOADTEST_OOM_COMMAND='ssh root@<ip> /srv/dalfk/loadtest-oom.sh' \
  ./deploy/scripts/loadtest.sh coincidence
```

- **Runner** — `python -m app.loadtest` (stdlib thread pool + urllib) from a
  repository checkout; `server/app/loadtest.py` is the CLI. Target the
  rehearsal stack described in Story 4.1, never the live catalog after cutover.
- **Verdicts** — `app/services/loadtest.py`: `percentile` (nearest rank),
  `build_report` (p95 + error-rate gates; coincidence adds trigger exit, OOM
  kills, ingest and rebuild completion), `render_markdown` for the checklist.
- **Pages** — URLs come from the public sitemap (home/catalog/book pages), with
  `--url` overrides; `--concurrency 100 --duration 30` is the documented run.
- **Search** — five Arabic queries rotate through `/api/search`; the report
  carries the p95, error rate and the 1 s budget.
- **Coincidence** — `deploy/scripts/loadtest-trigger.sh` runs on the droplet:
  `app.loadtest_fixture` builds a 200-page summary, submits it through the real
  media pipeline, appends `load_test_started`, waits for ingest completion and
  the builder's `build:done`. `loadtest-oom.sh` inspects `docker compose ps -a`
  so a restarted container cannot hide its OOMKilled predecessor.
- **Evidence** — `deploy/loadtest-reports/` (git-ignored) holds JSON + Markdown;
  `docs/runbooks/load-testing.md` holds the procedure, budgets and the evidence
  table; `deploy/scripts/cutover-checklist.md` carries the pass/fail rows and
  the 2 GB bump decision.
- **Tests** — `tests/test_loadtest.py` (percentiles/gates/coincidence/markdown)
  and `tests/test_loadtest_ops.py` (scripts/fixture/runbook/checklist contract).

## Production Platform & One-Command Deploy (Story 4.1)

The droplet is provisioned, hardened and deployed by one owner command. Ansible
is the developer path; `deploy/scripts/deploy.sh` is the thin owner wrapper.

```bash
cp deploy/provision.env.example ~/.dalfk-secrets/provision.env
chmod 600 ~/.dalfk-secrets/provision.env
./deploy/scripts/deploy.sh          # provision -> harden -> docker -> stack -> seed-restore
```

- **Compose** — `deploy/compose.yaml` runs the seven services (app, builder,
  Caddy 2.11, VictoriaMetrics, VictoriaLogs, Grafana, ntfy). Every service has a
  `mem_limit` and `restart: unless-stopped`. The app cap (448m) sits above the
  ingest spike; the builder is capped at 320m with
  `NODE_OPTIONS=--max-old-space-size=256`. Volumes: SQLite/media/staging,
  web-static, Caddy state, and one per telemetry service.
- **Caddy** — `deploy/caddy/site.caddy` holds the one header/CSP declaration,
  the 301 import, the API fence and the caching rules; `deploy/Caddyfile` (dev)
  adds `tls internal`, `deploy/caddy/prod.caddy` adds automatic ACME plus
  `/ntfy/*` and `/grafana/*` routes (`X-Robots-Tag: noindex`). Both are
  validated with `caddy validate` in the test/authoring loop.
- **Ansible** — `deploy/ansible/site.yml` runs roles in order:
  `droplet → hardening → docker → stack → restore`.
  - `droplet` is create-only: it queries droplets tagged `dalfk-ng`, reuses the
    tagged one on redeploys, and aborts on a same-named untagged droplet. The DO
    token is scoped to `droplet:create` + `droplet:read` + `ssh_key:read`; no
    delete/update scope exists, so automation cannot remove a droplet.
  - `hardening` disables password SSH (key-only, root `prohibit-password`) and
    enables UFW with only 22/80/443 open.
  - `docker` installs Docker Engine + Compose, creates a 4 GB `/swapfile`
    persisted in `/etc/fstab`, and sets `vm.swappiness=10`.
  - `stack` installs the checked-in files, generates the app/token/Grafana/ntfy
    secrets once under `/srv/dalfk/secrets`, writes `/srv/dalfk/.env` (0600),
    logs in to GHCR, pulls the CI images, runs `alembic upgrade head`, starts the
    serving/telemetry plane and provisions the ntfy orders-topic ACL.
  - `restore` copies the real legacy dump/media on a fresh droplet, runs the
    catalog/media/author/brand imports, writes `/srv/dalfk/.seeded`, then starts
    the builder for the first on-droplet prerender. CI passes
    `dalfk_seed_enabled=false` (the dump is never in the repo).
- **ntfy** — `deploy/scripts/ntfy-provision.sh` creates the per-device `orders`
  user, opens only the orders topic `read-write`, and writes a 0600 device token
  to `/etc/dalfk/ntfy-orders-token`. The compose default is `deny-all`; Caddy
  exposes only `/ntfy/*` behind that auth database.
- **CI/CD** — `ci.yml` builds and, on a main push, pushes both images to GHCR
  (`ghcr.io/<repo>:<sha>` + `-builder:<sha>`). `deploy.yml` waits for that CI run
  (`workflow_run`, conclusion success), installs Ansible, writes the owner
  provision env/SSH key from repository secrets, and runs the same playbook with
  the immutable SHA tags. With no deploy secrets it reports
  `deploy_enabled=false` and exits green.
- **Runbook** — `docs/runbooks/production-deploy.md` (bilingual) is the owner
  surface: prerequisites, the one command, verification, secrets and the
  post-cutover token revocation.
- **Local validation** — `docker compose -f deploy/compose.yaml config`, the two
  `caddy validate` runs, `ansible-playbook --syntax-check` and
  `ansible-lint deploy/ansible/site.yml` (the repo's `.ansible-lint` skips only
  the shared-namespace naming rule) are the mechanical checks;
  `server/tests/test_production_deploy.py` pins the contract.

## CSP & Hydration (Story 1.12)

React Router 7's prerender ships per-page hydration data as inline `<script>`s.
The Story-1.1 `script-src 'self'` policy blocked them all, so no page hydrated
behind Caddy. The architecture was amended on 2026-11-23: `script-src` carries
`'unsafe-inline'` beside `'self'`; every other directive is unchanged.

- **Policy** — `deploy/Caddyfile` is the single declaration (the dev compose
  stack mounts it read-only; production templates must match it). The dated
  justification comment points at
  `docs/decisions/0002-csp-unsafe-inline-hydration.md`.
- **Assertion** — `server/tests/test_deploy_contract.py` asserts the amended
  full policy (not just `default-src`), requires the dated hydration
  justification, and scans every file under `deploy/` for a drifting CSP. The
  dev stack must keep mounting `./Caddyfile`.
- **Probe** — `apps/web/scripts/hydration-probe.mjs` (`pnpm --filter web
  probe:hydration`) talks to the real stack through Caddy: it loads
  `/search/?q=القانون`, requires book links (> 0), toggles the header
  disclosure (focus lands in the field), opens a book's JacketPairViewer,
  advances to the back cover, loads `/admin/login` (optionally signs in with
  `DALFK_PROBE_ADMIN_NAME` / `DALFK_PROBE_ADMIN_CODE`), and fails on any
  `securitypolicyviolation` or CSP console message. Point it at the stack with
  `DALFK_PROBE_BASE_URL`; pass `--json` for evidence.
- **Seed fixture** — the Story-1.2 seed is media-free, so
  `uv run --directory server python -m app.seed_demo_media` ingests a demo
  front/back jacket for `code-civil-marocain-2024` through the one pipeline
  (idempotent). A migrated catalog already has jackets and needs no fixture.
- **Evidence 2026-11-23** — probe against `https://localhost:8443`: 48 search
  links, menu open + focused, back cover loaded, admin signed in, 0 CSP
  violations. Story 1.13 wires the same probe into compose-smoke in CI.

## Compose Smoke Through Real Caddy (Story 1.13)

`deploy/scripts/compose-smoke.sh` is the blocking gate for the proxy-blind
class: the Docker pair, the legacy 301 pattern, and the CSP/hydration block all
passed CI while broken behind Caddy. The script boots the real Compose stack
(Caddy + app + builder) on an isolated project and a fresh seeded volume, then
runs the Story-1.12 hydration probe.

```bash
./deploy/scripts/compose-smoke.sh          # build (if needed), boot, seed, probe
SMOKE_SKIP_BUILD=1 ./deploy/scripts/compose-smoke.sh   # use existing images
```

- **Isolation** — project `dalfk-ng-smoke`, host ports 9443/9080, so it can run
  beside a dev stack on 8443. It removes its own volumes before and after.
- **Seeding** — migrate + `app.seed` + `app.seed_demo_media` run in one-off
  `app` containers *before* the services start: the app's startup queries the
  schema and the builder's first prerender must already see the catalog.
- **Env** — uses the root `.env` when present (never rewrites it); otherwise it
  copies `.env.example` with fresh secrets and removes it on exit.
- **Failures** — exits non-zero, dumps `compose ps` + all stack logs, and keeps
  the probe evidence (console log, CSP violations) in `SMOKE_EVIDENCE_DIR` or a
  temp dir.
- **Budget** — the measured smoke phase (after image build) must be ≤ 300 s
  (`SMOKE_BUDGET_SECONDS`). Recorded run 2026-11-23: **19 s** (`search-results:
  62`, menu focused, demo jacket back cover, admin loaded, 0 CSP violations).
- **CI** — the `compose-smoke` job is blocking (`needs: docker`), installs
  Chromium, and runs the same script. Breaking the Caddy CSP makes the probe
  fail and the job red — verified locally on 2026-11-23.

## Named Staff Accounts & Sign-In (Story 2.1)

- **Schema** — `staff_accounts` holds account name, TOTP secret, `is_active`,
  the single `can_manage_users` flag, and the owner-only Argon2id
  `password_hash`. There are no roles/permissions tables. `change_log.actor_id`
  now references the account, so attributed rows outlive the person.
- **Helper flow** — `python -m app.create_staff --name chafika --qr-path chafika.png`
  creates a TOTP-only account and prints/saves the Google Authenticator QR.
  `create_staff_account` has no password parameter; helpers have NULL hashes.
- **Owner bootstrap** — `python -m app.bootstrap_owner --name owner --enroll-totp
  --qr-path owner.png` sets the Argon2id password and `can_manage_users`; TOTP
  is optional. Run once on a fresh deployment.
- **Routes** — `POST /api/auth/login` (name + code; owner also password),
  `GET /api/auth/session`, `POST /api/auth/logout`. Session cookie:
  itsdangerous-signed, 12 h sliding, HttpOnly, Secure, SameSite=Strict; no JWT
  exists. Login is limited to 5/min/IP by slowapi with an Arabic 429.
- **Lockout** — ten consecutive failures on one account lock it for five
  minutes (HTTP 423 with `Retry-After: 300`), independently of the IP limit.
  Use `settings.login_rate_limit_enabled = False` in tests to exercise lockout.
- **Attribution** — `routes.auth.current_staff` is the dependency future admin
  mutations use; pass `actor_id=account.id` into catalog services so
  `change_log` records the person (`actor_kind=staff`). `tests/test_staff_auth.py`
  proves a representative mutation is attributed.
- **Admin UI** — `apps/admin/src/router.tsx` is the react-router declarative
  router at `/admin/`. Public-to-admin boundary: the root loader checks
  `/api/auth/session` and redirects unauthenticated visitors to `/login`; the
  login route has both staff (name + code) and owner (password + optional code)
  modes. See the Story 2.2 section below for the shell and catalog list.

## Admin App (Story 2.2)

`apps/admin/` is the auth-gated SPA served at `/admin/`. The build is a static
bundle; FastAPI mounts `DALFK_ADMIN_ROOT` with a history fallback so a page
refresh on `/admin/books` returns `index.html` instead of a 404.

```bash
pnpm --filter admin dev       # Vite on 5174, /api proxied to :8000, base /admin/
pnpm --filter admin build     # dist/ → mount with DALFK_ADMIN_ROOT=apps/admin/dist
```

- **Router** — react-router declarative mode (`createBrowserRouter`,
  `basename: "/admin"`). Loaders are the only server-state boundary; catalog
  rows are never copied into Zustand. The root loader is the auth gate and the
  books loader redirects a 401 to `/login`.
- **API** — `apps/admin/src/lib/api.ts` normalizes both error envelopes
  (`{detail, code}` and `{error: {code, message_ar}}`) into `ApiError`, whose
  `message` is the Arabic sentence the UI renders. No stack traces or machine
  codes reach staff.
- **Shell** — RTL header → primary nav → main landmarks, Arabic labels, and
  56px targets (`min-h-14`). `ADMIN_NAV_ITEMS` in `src/strings.ts` lists only
  shipped surfaces; do not add ledger/stats/accounts entries before their
  stories land.
- **Books list** — `GET /api/admin/books?q=&page=` (session-gated, 25/page,
  includes drafts and the neutral `unknown` stock state). It lives in
  `services/admin_catalog.py`, separate from the public listing rules.
  `BOOK_ROW_CLASS` is shared by real rows and skeletons, so loading never
  shifts geometry; revalidation keeps existing rows and announces itself in a
  fixed-height status line.
- **No dashboard cosplay** — no charts, widgets, counters, or RBAC trees
  anywhere in the admin.

## Book/Edition Editor (Story 2.3)

`/admin/books/:id` edits the work and its latest edition in one atomic save.
The route is lazy-loaded so React Aria + react-hook-form stay out of the
login/list first load.

- **Endpoints** — `GET /api/admin/books/{id}`, `GET /api/admin/options`
  (authors + categories for autocomplete), `PUT /api/admin/books/{id}` (book +
  edition in one transaction), `POST /api/admin/editions/{id}/publish` and
  `/unpublish`. All ride `current_staff`; every write passes `actor_id`.
- **Atomic form save** — `services/catalog.update_book` and `update_edition`
  validate before assigning; the router rolls the session back on any
  `CatalogError`, so a bad edition field never half-writes the book. Errors
  return `{detail, code, fields: {snake_case: message}}`; the SPA maps those to
  react-hook-form field paths and renders them beneath the control. A save
  with no changes writes no log row.
- **Field rules** — Arabic fields default `dir="rtl"`; French title, ISBN and
  dates carry `dir="ltr"` on their own element. Attribution name is required
  only for `distributed_for` / `co_published`. Pickers are autocomplete-first;
  no create-entity dialog exists mid-selection.
- **Stock + publish truth** — an edition cannot be published while its stock
  is `unknown`, and a published edition cannot be set back to `unknown`
  (FR-12's honesty). Publishing writes `edition_published` and, when the work
  has no current edition, sets the newly published one current. Unpublishing
  clears `is_current` so the draft disappears publicly, reversibly.
- **Rebuild** — every catalog mutation writes `change_log`; the builder polls
  `/api/internal/rebuild-state`, so publish/stock changes reach the public
  pages through the same debounced rebuild (~1–3 min). The UI states this.
- **UI copy** — `editorStrings` in `src/strings.ts`; pure form conversion
  (`toFormValues`, `buildUpdatePayload`, `SERVER_FIELD_TO_FORM`) lives in
  `src/lib/editor-form.ts` and is unit-tested without a DOM.

## Clone-to-New-Edition (Story 2.4)

`POST /api/admin/editions/{id}/clone` (session-gated) creates the next draft
from a published edition; the editor's «نسخة جديدة» button invokes it and
reopens the same book on the clone.

- **Carried truth** — same book (title/authors/category), price, and physical
  dimensions. **Reset** — neutral `unknown` stock, no ISBN, print date, page
  count, or media (the new printing's jacket/summary arrive through Story 2.5).
- **Lineage** — the clone stores `supersedes_edition_id = source` at creation
  (always newer → older, `set_supersedes` rejects cycles); logs
  `edition_cloned` + `edition_superseded` with the acting account.
- **Publish** — `catalog.publish_and_activate` publishes the clone, and when
  the superseded edition is the current public one, makes the clone current and
  clears the predecessor's flag. The old public page then renders
  «غير محدّثة» plus its one-tap successor link (Story 1.6).
- **Admin selection** — admin reads (list and editor) use the highest edition
  number, so a freshly cloned draft outranks the still-current published
  edition. Public reads remain bound to the single `is_current` flag.
- **Slug** — derived from the source slug with the current year replacing any
  trailing print year (`code-civil-marocain-2024` → `code-civil-marocain-2026`),
  with a numeric suffix on collision; staff never invent a URL.
- **Stock honesty** — a fresh clone cannot be published until its stock is
  confirmed (the neutral state is never a public claim).

## Scanner Bridge & Jacket Capture (Story 2.5)

The book editor renders `MediaIngestPanel` for the selected edition: two phone
camera slots (front/back) and a summary drop-zone, then the edition's job list.

- **Endpoints** — `GET /api/admin/editions/{id}/media` (current watermarked
  URLs + up to 20 job summaries), `POST /api/admin/editions/{id}/media/{kind}`
  (multipart `file`, answers 202 with the queued job), `GET /api/admin/ingest/jobs`
  and `POST /api/admin/ingest/jobs/{id}/retry`. All session-gated and
  attributed; no route constructs or mutates a job row directly.
- **Pipeline, not a parallel path** — uploads go through
  `services/media/jobs.submit_ingest_job`: content sniffing (never filename or
  MIME), size caps (images 15 MB, PDFs 50 MB), staging outside the served
  volume, then the background runner validates/watermarks/stores and writes the
  edition asset + `media_ingested`. The upload body is read one byte past the
  cap so an oversized body never lands in memory.
- **Failed uploads** — the pipeline's `{error: {code, message_ar, cause_ar,
  next_step_ar}}` envelope is returned verbatim; the SPA renders cause and next
  step and stores nothing. A failed *job* keeps its staged source, so
  «أعد المحاولة» requeues it without a re-upload (`media_ingest_retried`).
- **Preview before publish** — the panel polls only while a job is pending or
  processing; when done it shows the already-watermarked asset
  (`ingest_jobs.result.primary_url`) with the watermark-verified badge. PDFs
  preview in an iframe (`frame-src 'self'` in Caddy's CSP).
- **Capture UX** — `<input type="file" capture="environment">` behind a 56px
  label for each jacket, so the phone opens the camera on one screen and the
  upload starts the moment the shot is confirmed.
- **SC-3 evidence** — the timing protocol and blank sign-off table live in
  `docs/runbooks/sc3-new-edition-timing.md`; the automated suites prove the
  machinery, a human trial proves the < 5-minute bar.
- **Tests** — worker machinery is disabled in `DALFK_ENVIRONMENT=test`, so
  `tests/test_admin_media.py` enqueues through the API and then drives
  `process_job` explicitly.

## Account Management via the Manager Flag (Story 2.6)

`/admin/accounts` is the manager roster. The route is only rendered for an
account holding `can_manage_users`; a helper who types the URL is redirected to
`/books` by the loader, and the API refuses every manager endpoint with an
Arabic 403.

- **Endpoints** (all behind `require_manager` in `routers/admin.py`):
  `GET /api/admin/accounts`, `POST /api/admin/accounts`,
  `POST /api/admin/accounts/{id}/deactivate`,
  `POST /api/admin/accounts/{id}/reissue-totp`. Every mutation passes the
  acting manager as `actor_id`, so `change_log` carries
  `user_created` / `user_deactivated` / `totp_re_issued` attributed to them.
- **Creation** — TOTP-only helper (no password parameter exists); the response
  carries the enrollment QR data URL exactly once. The manager screen forces
  `can_manage_users=False`; the flag is bootstrapped only by
  `python -m app.create_staff --manager` / `bootstrap_owner`.
- **Deactivation** — sets `is_active=False`; `current_staff` re-reads the row on
  every request, so the helper's existing cookie stops working immediately and
  sign-in answers 403. Self-deactivation is refused; an inactive account is a
  no-op.
- **TOTP re-issue** — replaces the secret (old six-digit codes no longer
  verify), clears lock/failure counters, returns a fresh QR, and logs the
  action. The old phone's authenticator is useless from that moment.
- **No access machinery** — the flag is one boolean shown as a «مدير» badge;
  there is no roles table (schema guard) and no access UI (the SPA source guard
  `src/no-access-ui.test.ts` forbids RBAC vocabulary/routes anywhere).
- **Tests** — `tests/test_admin_accounts.py` covers the 403 gate, creation +
  QR + sign-in parity, stale-code invalidation, session death on deactivation,
  and attribution for each action.



## Order Ledger (Story 5.1)

The admin's `/orders` page is the shop's memory: one row per order from every
channel, and an inline quick-add row for phone/WhatsApp orders.

- **Schema** — `orders` (Alembic `f6a7b8c9d0e1`) stores only `name`, `phone`,
  `city`, `note`, JSON `line_items`, `source` (`web`/`whatsapp`/`phone`),
  `state` (`new`/`contacted`/`prepared`/`done`/`cancelled`), timestamps and
  `total_centimes` (integer). No payment/card/transaction field exists.
- **Service** — `app/services/orders.py` owns normalization, the server total
  (`quantity × unit price`), duplicate detection and the `order_created`
  change-log row (`actor_id` attribution; no phone/name in the payload).
- **Quick-add** — `POST /api/admin/orders/quick-add` (session + freeze gate)
  accepts free text or an attached `book_id`; a same-phone order inside
  `DALFK_ORDER_DUPLICATE_WINDOW_MINUTES` (10) answers **409** with
  «هل هذا الطلب موجود؟» and `duplicateOrder`; `confirm_duplicate: true`
  creates the second order. Field errors are Arabic and mapped beneath fields.
- **Ledger** — `GET /api/admin/orders` is today's list in the shop timezone
  (`DALFK_SHOP_TIMEZONE`, default `Africa/Casablanca`), newest first, with
  source/state labels, phone and timestamps. `GET /api/admin/orders/book-options`
  is the title search-as-you-type endpoint (current-edition price hint).
- **SPA** — `apps/admin/src/routes/orders.tsx` + `components/order-ledger.tsx`.
  The quick-add row is the first thing in the main content; every field has a
  visible Arabic label; the empty state is «لا توجد طلبات اليوم» with the row
  still ready. The row remounts after a successful add (`resetToken`).
- **Tests** — `tests/test_orders.py` (schema inventory, totals, attribution,
  duplicate window, today list), `tests/test_admin_orders.py` (session gate,
  201/409/confirm, book options, freeze) and `apps/admin/src/orders.test.tsx`
  (labels, empty state, duplicate prompt, source words).

## Order Card & State Transitions (Story 5.2)

The ledger's Order Card advances with one tap per state and never depends on
memory. The four operational buttons («جديد / تم التواصل / تم التجهيز / تم»)
are a `role="radiogroup"` with `aria-pressed` and 56px targets; cancellation is
a separate disclosure that requires a reason.

- **Schema** — Alembic `a7b8c9d0e1f2` adds `contacted_at`, `prepared_at`,
  `done_at`, `cancelled_at`, `cancel_reason` to `orders`.
- **Service** — `orders.transition_order` sets the state, its timestamp and an
  attributed history row in one commit: `order_contacted`, `order_prepared`,
  `order_completed` (done), `order_cancelled` (payload carries the reason), or
  `order_reopened`. Tapping the current state is a no-op; mis-taps are corrected
  by tapping another state, leaving the earlier timestamp as history.
- **API** — `POST /api/admin/orders/{id}/transitions` with `{state, reason}`;
  session + freeze gated, Arabic field error when cancelling without a reason,
  Arabic 404 for a missing order, and the full order payload back.
- **Stale flag** — `orders.is_stale` counts only **working** minutes between
  creation and now using `DALFK_SHOP_TIMEZONE`, `DALFK_SHOP_OPEN_HOUR` (9),
  `DALFK_SHOP_CLOSE_HOUR` (18) and `DALFK_SHOP_WORKDAYS` (0–5, Mon–Sat). Only
  an order still `new` after **more than 4 working hours** is stale; the list
  puts stale rows first and the card shows a text + `role="status"` warning.
- **Polling** — `LEDGER_POLL_MS = 30_000`; `OrdersRoute` revalidates on that
  interval. Existing rows stay mounted (no skeleton/loading overlay); a
  fixed-height `aria-live` line says «جارٍ تحديث الطلبات…».
- **UI** — state timestamps render under the buttons; the cancellation
  disclosure has a labeled «سبب الإلغاء» and «تأكيد الإلغاء» and never a
  confirmation dialog for normal state taps.
- **Tests** — `tests/test_order_transitions.py` (timestamps/events/no-op/mis-tap/
  cancellation/working hours/stale), extra cases in `tests/test_admin_orders.py`,
  and the state-row/stale/cancel/poll assertions in `apps/admin/src/orders.test.tsx`.

## The Parrot — Three Channels in 60 Seconds (Story 5.3)

Every order announces itself server-side: the device's **sound** (ntfy priority
5), the **push** to the ACL-protected `orders` topic, and an **email** through
the Story-2.7 SMTP queue. Both legs are durable `jobs` rows queued in the
transaction that creates the order — no open admin tab is involved.

- **Service** — `app/services/parrot.py`. `orders.create_order` calls
  `parrot.queue_order_alert` for **every** source, so the quick-add row and the
  future public checkout share one hook. An unconfigured channel queues
  nothing (local dev never invents an undeliverable job).
- **Minimized push** — `build_push_payload` carries exactly `topic`, `title`,
  `message` («طلب جديد»), `order_id`, `priority` (5), `tags`
  (`rotating_light`). No name/phone/city/note/title/total; customer details are
  read from the Ledger (DR-3).
- **Publish** — `send_via_ntfy` POSTs JSON to `DALFK_NTFY_BASE_URL` with a
  Bearer device token when set, else HTTP Basic for the `orders` service user.
  Production uses `http://ntfy:80` inside the compose network; an empty base
  URL disables the leg.
- **Worker** — `run_pending_pushes` mirrors the email worker: `notify.claim_job`
  (one atomic claim shared by both pollers), 3 attempts, Arabic retry/exhausted
  copy, `jobs.error_code` `ntfy_retry`/`ntfy_send_failed`. `main.py` starts
  `parrot.push_worker_loop` beside the email poller (`DALFK_PUSH_POLL_SECONDS`,
  10 s) and stops it in the lifespan.
- **Email leg** — `queue_email` → `DALFK_ORDER_ALERT_EMAIL` (else
  `DALFK_SMTP_FROM`). Subject «طلب جديد #id»; body carries the order id,
  source, book lines and computed total plus the Ledger link — never the
  customer's name, phone, city or note.
- **ACL** — ntfy runs `NTFY_AUTH_DEFAULT_ACCESS=deny-all`: anonymous
  subscribe/publish is refused (403). `deploy/scripts/ntfy-provision.sh` opens
  only `orders` read-write for the `orders` user (and `uptime` write-only for
  the free prober). Staff devices get **per-device** tokens via
  `deploy/scripts/ntfy-enroll-device.sh <label>` (0600 files under
  `/etc/dalfk/ntfy-tokens/`, `--rotate` for a replaced phone).
- **One subsystem** — Grafana's `dalfk-alerts` posts to the same `orders`
  topic; the external uptime prober uses the write-only `uptime` topic. Both
  ride ntfy, not a second vendor.
- **NFR-11 measurement** — `docs/runbooks/order-notifications.md` holds the
  ten-order/60-second protocol and the sign-off table for Story 5.10. The
  automated half (`tests/test_parrot.py`) drives ten consecutive orders through
  a real local HTTP endpoint and a captured mailbox, asserting all three
  channels and the whole run under 60 s.
- **Tests** — `tests/test_parrot.py` (payload minimization, every source queues
  both legs, delivery measurement, token/basic auth, retry/exhaustion, the
  quick-add route) and `tests/test_parrot_ops.py` (deny-all compose config,
  read-write-only ACL, enrollment helper, in-network credentials, runbook).

## The Cart Without an Account (Story 5.4)

A visitor gathers titles in a light tray that survives reloads and never asks
for an account. The cart is the **only** persisted client state and its total is
derived from the fixed per-book price on every read.

- **Store** — `apps/web/app/components/cart/cart-store.ts`: Zustand 5 +
  `persist` → localStorage key `dalfk-cart`, `version: 1`, `partialize` storing
  only `items`, `migrate` dropping foreign shapes / deduping / clamping and
  capping at **100 line items** (quantity 1…99). `skipHydration: true`; the
  header calls `persist.rehydrate()` in an effect, so the prerendered page is
  identical with no count (NFR-16). A no-op storage keeps the build and unit
  tests free of `localStorage`.
- **Open state** — `cart-ui.ts` is a non-persisted store: a reload never
  reopens an overlay.
- **Add** — `AddToCartButton` on every orderable `BookCard` (available /
  on-order; an out-of-print card never offers an add it cannot honour) and the
  book page's ThumbBar primary `«اطلبه الآن»` (`onPrimaryClick`); the `tel:`
  href remains the complete no-JS order path. Adding keeps the visitor in
  place; the header's polite live region announces the new count.
- **Header** — `CartIndicator` (trigger + lazily imported sheet) sits in the
  nav row beside search; at 360px the trigger is icon + count and the nav gap
  tightens (`gap-x-2 sm:gap-x-5`) so the book page's fold contract is untouched.
- **Sheet** — `CartSheet` is a native modal `<dialog>` (focus trap, inert
  background, Escape/backdrop/swipe-down close, focus + scroll restoration via
  `use-modal-dialog`): `~85dvh` bottom drawer on mobile, inline-end side sheet
  (`md:w-[24rem]`) on desktop. `CartSheetContent` is presentational and
  store-free: cover thumb, title, stepper («زد/أنقص كمية …»), line total,
  remove («احذف «…»»), a polite running total, «إتمام الطلب» → `/checkout`
  (Story 5.5 ships the route) and «متابعة التصفّح» to close. Empty state:
  «سلّتك فارغة» + «تصفّح الإصدارات» — never a disabled checkout.
- **Bundles** — the sheet is a dynamic import (`lazy`), entering no bundle
  until the tray opens.
- **Tests** — `tests/cart-store.test.ts` (add/merge/cap/clamp/remove/total,
  versioned migration, persist options), `tests/cart-surfaces.test.tsx`
  (prerender trigger, dialog pattern and breakpoints, empty state, line-item
  labels, totals, card gating) and `tests/e2e/cart.spec.ts` (add → badge →
  sheet → stepper → reload persistence → remove; desktop side sheet; the book
  page's primary action).

## One-Screen Checkout (Story 5.5)

`POST /api/orders` is the site's only open write; `/checkout` is the one screen
that calls it. The cart's total is guidance — the server prices the order from
the catalog.

- **Endpoint** — `server/app/routers/orders.py`, public (no session), in the
  `/api` prefix. A honeypot field (`website`) returns `201 {"status":"discarded"}`
  and writes nothing; the 10-orders/min/IP window (`app.state.order_rate_limiter`,
  `SlidingWindowLimiter`) answers a graceful Arabic 429 with `Retry-After`.
  No CAPTCHA exists anywhere.
- **Service** — `orders.create_web_order`: trims and bounds name/city/note,
  validates the phone, resolves every slug to a published edition in
  `available`/`on_order` stock, merges duplicate slugs, reads each unit price
  from the edition and computes the total. Line items carry the book id and
  title; `order_created` logs source/quantity/total (never customer PII); the
  Story-5.3 parrot queues from the same transaction. Unknown/unavailable books
  answer Arabic `fields.items` errors and write nothing.
- **Phone** — `orders.normalize_public_phone` accepts Moroccan local (05/06/07),
  `+212`/`00212` and GCC codes (966/971/974/965/973/968) with their valid
  prefixes; anything else is refused with one specific Arabic sentence.
  `display_public_phone` renders `06 12 34 56 78` / `+966 50 123 4567`; the
  promise is `طلبك أُرسل. سنتصل بك اليوم على الرقم …` (DR-4, no payment).
- **Page** — `apps/web/app/routes/checkout.tsx` prerenders a shell (hydrates
  after first paint, like the header badge), carries `robots: noindex`, and is
  in the builder's `prerender` superset but never in `sitemap.xml`. The
  stateful body lives in `components/checkout/checkout-view.tsx`.
- **Form** — React Aria `TextField`/`Label`/`Input`/`TextArea`/`FieldError`
  (checkout route chunk only; `react-aria-components` is not in other pages'
  bundles). Visible labels, blur validation, the live phone echo plus the
  `06X XX XX XX` shape, values kept on every error, submit never disabled, busy
  label `جارٍ الإرسال…`. The summary and computed total sit above the fields;
  the WhatsApp link carries every line and the total; an empty tray is
  `سلّتك فارغة` + `تصفّح الإصدارات`.
- **Confirmation** — one `role="status"` `aria-atomic` sentence from the server
  (client fallback formats the phone locally); a placed order clears the tray.
- **R2 gate** — `docs/runbooks/r2-launch-checklist.md` makes the CNDP prior
  declaration a hard gate before the flip, with the parrot 10/60 and a11y/device
  evidence rows (Story 5.10 compiles the bundle).
- **Tests** — `server/tests/test_public_orders.py` (totals from the catalog,
  client prices ignored, multi-line/merge, phone matrix, field copy, honeypot,
  throttle, parrot legs, prerender-vs-sitemap, checklist contract),
  `apps/web/tests/phone.test.ts`, `apps/web/tests/checkout.test.tsx`, and
  `apps/web/tests/e2e/checkout.spec.ts` (blur error, kept values, mocked POST,
  atomic confirmation, cleared tray, WhatsApp total, empty state).

## Tap-to-Act & the Returning Customer (Story 5.6)

Recognition is by phone number alone (FR-23): the Order Card carries two real
links and the customer's other orders. There is no account, login prompt or
profile anywhere in the product.

- **Server** — `orders.ledger_payload` enriches the day's list with
  `customerHistory` (the same normalized number's other orders, newest first,
  capped at `CUSTOMER_HISTORY_LIMIT` = 5) and `customerOrderCount` (lifetime,
  including the current order). Entries carry only `id`, `title`, `source`,
  `state`, `totalCentimes`, `createdAt` — never phone/name/note. Two bounded
  queries per request: a group-by count and a `row_number()` window
  (`rank <= limit + 10`), so a loyal customer's decade of orders never rides a
  request. `order_payload` (single-order responses) omits both fields; the SPA
  types mark them optional.
- **UI** — the card's phone is a `<a href="tel:…">` (digits, dials on any
  device) and a WhatsApp `<a href="https://wa.me/…">` whose number is
  internationalized by `apps/admin/src/lib/phone.ts` (`0612345678` →
  `212612345678`, `00…` stripped, GCC digits pass through). Accessible names
  state the action and the number: «اتصل بالعميل على الرقم …» / «راسل العميل
  على واتساب على الرقم …»; targets are ≥44px and icons are decorative.
- **Returning block** — `customerOrderCount > 1` renders «عميل عائد — N …»
  plus «طلبات أخرى لهذا الرقم» listing each entry's title, total, state word
  and timestamp. A first-time customer sees nothing extra.
- **Evidence** — `docs/runbooks/r2-launch-checklist.md` row 9 records the
  FR-22 tablet check (both intents) as an R2 gate.
- **Tests** — `tests/test_customer_history.py` (order, cap, first-time,
  normalized numbers, minimal payload, two-query bound, same-day pair,
  checklist contract), the wire-shape case in `tests/test_admin_orders.py`,
  `apps/admin/src/phone.test.ts`, and the tap/history/no-account assertions in
  `apps/admin/src/orders.test.tsx`.

## The Packing Slip (Story 5.7)

One sheet per order, printable at the shelf (FR-24): lines and quantities, the
customer's city and note, the computed total as guidance, and the shop's
contact details — admin chrome dropped.

- **API** — `GET /api/admin/orders/{id}` (session-gated) reads one order in any
  state or day, with an Arabic 404. It is the slip route's only data source.
- **Route** — `/admin/orders/:orderId/slip` (`routes/packing-slip.tsx`), under
  the auth-gated shell; 401 redirects to `/login`, other failures reach the
  shared `ErrorPanel`.
- **Sheet** — `components/packing-slip.tsx`: shop name + phone/WhatsApp links,
  order number, date, state word, customer name/phone/city/note, a table of
  book/quantity/unit price/line total, the computed total labelled «المجموع
  للتوجيه عند التجهيز», and the shop contact block. The screen keeps
  «اطبع الوصل» (`window.print()`) and «العودة إلى السجل».
- **Card action** — every Order Card carries «طباعة وصل الإرسال» as a real link
  to the slip, with an accessible name including the book title.
- **Print stylesheet** — the shell's skip link and header carry `print:hidden`
  and `main` drops its padding/width (`print:p-0 print:max-w-none`); the sheet
  switches its rules to `print:border-ink` for monochrome legibility, and its
  own controls are `print:hidden`.
- **Shared helpers** — `lib/money.ts` and `lib/datetime.ts` are now the single
  display formatters for the ledger, the card and the slip, so screen and paper
  can never disagree.
- **Evidence** — R2 checklist row 10 records the actual-printer run with a
  mixed-quantity order.
- **Tests** — `tests/test_admin_orders.py` (single-order read, session gate,
  Arabic 404, checklist contract), `apps/admin/src/packing-slip.test.tsx`
  (mixed quantities, customer block, state, shop contact, guidance wording,
  print classes), and the card-link case in `orders.test.tsx`.

## The Gulf Welcome Mat (Story 5.8)

`/pages/gulf` is the page a GCC buyer finally lands on: how ordering works
here, and a conversation start that is counted without a third-party tracker.

- **Route** — `apps/web/app/routes/page.tsx` (`pages/:slug`); the only known
  slug is `gulf` (anything else is a 404). It is prerendered, canonical and
  sitemap-listed, and linked from the public footer.
- **Copy** — `components/gulf-page-view.tsx` + `gulf-page.strings.ts`: WhatsApp
  and email CTAs, three steps (message the titles → a per-order shipping quote
  → bank transfer after confirmation), what to include in the message, the
  DR-4 framing («لا دفع على الموقع، ولا حساب مطلوب») and a catalog link. No
  images on the page itself, so weak 3G pays only for text.
- **OG card** — `meta` uses `shareMeta` with the canonical `/pages/gulf`, an
  Arabic title/description and the brand photo's WhatsApp-safe JPEG sibling
  (the page's only image, loaded by chat clients, not by the page).
- **Contact mailbox** — `DALFK_CONTACT_EMAIL` (default
  `contact@daralafak.com`) is read by the build-time loader and passed to the
  builder by both compose files; `.env.example` documents it.
- **Contact taps** — `POST /api/analytics/contact-tap` `{page, channel}`:
  the server allow-lists `page=gulf` and `channel ∈ {whatsapp,email}`,
  derives `/pages/gulf` itself, and appends one `contact_tap` row with
  `{channel, page}` — no identity, no referrer. 204 on success, Arabic 400 for
  an unknown tap, Arabic 429 after 30 taps/min/IP. The client beacon
  (`lib/contact-tap.client.ts`) is `fetch(..., keepalive)` in `onClick`; it
  never prevents the real link from opening and ignores every failure.
- **Measurement** — the existing admin stats surface (`/admin/stats`) already
  counts and Arabic-labels `contact_tap` (Story 4.2), so SC-12 begins with no
  schema or UI change.
- **Gates** — the sitemap entry places the page in the axe suite automatically;
  `reflow.spec.ts` (320px) and `scripts/lighthouse-gate.mjs` include it.
- **Tests** — `server/tests/test_contact_tap.py` (row shape, channels, invalid
  taps, throttle, stats count, sitemap), `apps/web/tests/gulf-page.test.tsx`
  (copy, real links, DR-4 framing, OG card) and
  `apps/web/tests/e2e/gulf.spec.ts` (content, the counted WhatsApp tap, footer
  reachability).

## Customer Data Lifecycle (Story 5.9)

Stored minimal, deleted in one action, anonymized on schedule. `orders` now
carries `anonymized_at`; `phone` is nullable so a deleted row truly holds no
identity. The sale (lines, totals, states, timestamps) stays as anonymous
history.

- **Service** — `app/services/customer_data.py`:
  `delete_customer_data` clears name/phone/city/note and stamps
  `anonymized_at`, logging `customer_data_deleted` (`reason: request`) with the
  acting account and no PII. `anonymize_expired_orders` (daily job) reduces
  **terminal** orders (done/cancelled) whose last update is older than a
  calendar **24 months** (`months_before`, not 730 days), logging
  `order_anonymized` (`reason: retention`); re-runs are no-ops.
  `correct_customer_data` validates a Moroccan/GCC phone, updates only the four
  fields, logs `customer_data_corrected`, and clears `anonymized_at` when the
  customer supplies their identity again.
- **API** — `POST /api/admin/orders/{id}/redact` (one-action deletion) and
  `PATCH /api/admin/orders/{id}/customer` (rectification); both session- and
  freeze-gated, Arabic 404/400 field copy, payload back.
- **Card** — `CustomerDataTools` in the Order Card: «انسخ بيانات العميل»
  (access), «صحّح بيانات العميل» (rectification form with per-field errors),
  «احذف بيانات العميل» (warning + «احذف البيانات نهائيًا»). An anonymized card
  shows «بيانات العميل محذوفة» with no call/WhatsApp links; the packing slip
  prints the same honest phrase.
- **Schedule** — the app scheduler (shared with the monthly media audit) runs
  the retention job daily at `DALFK_ORDER_ANONYMIZATION_HOUR:MINUTE` (default
  03:15 Africa/Casablanca), after the 02:30 backup.
- **Backups** — never queried as customer records; deletions propagate by
  rotation: local archives 7 days, OneDrive 30 days (`rclone delete
  --min-age 30d`). The bilingual runbook is
  `docs/runbooks/customer-data-lifecycle.md`; R2 checklist row 11 attaches it.
- **Schema** — Alembic `b8c9d0e1f2a3` (nullable phone + `anonymized_at`);
  `test_orders.py`'s inventory test asserts the new column and nullability.
- **Tests** — `tests/test_customer_data.py` (live-row inspection, 24-month
  boundary, idempotence, idempotent job, rectification + Arabic errors,
  scheduler wiring, runbook contract, API session/404/freeze/validation),
  plus the admin lifecycle render cases and the slip's deleted-customer case.

## R2 Release Gates (Story 5.10)

The R2 public and staff surfaces are held to the same blocking gates as R1;
this story extends the automated suites and records the manual evidence.

- **axe** — `a11y.spec.ts` keeps the sitemap sweep (Gulf included) and adds
  `/checkout` explicitly in both states: the empty tray and the real form
  (seeded through `tests/e2e/cart-seed.ts` writing the versioned `dalfk-cart`
  payload before boot). Zero critical violations, 99 routes.
- **Reflow / forced colors** — `reflow.spec.ts` adds `/pages/gulf` and a
  seeded `/checkout` at 320px, plus a forced-colors pass asserting the field
  labels, running total and primary action stay textual.
- **Keyboard** — `checkout-keyboard.spec.ts` (Playwright project `keyboard`):
  tab order is summary link → name → phone → city → note → submit; the focus
  ring is 2px; a failed submit focuses the first invalid field. `cart.spec.ts`
  proves Escape returns focus to the header trigger. The Ledger's keyboard
  contract (native radiogroup, `<details>` disclosures, no positive
  `tabindex`) is pinned by `apps/admin/src/orders.test.tsx`.
- **Manual evidence** — `docs/accessibility-release-checklist.md` now carries
  the R2 five-page letter (home, book, author, checkout, Ledger), the
  VoiceOver/TalkBack scripts for checkout and the Ledger (atomic confirmation,
  polite running total, radiogroup state row, announced stale flag), the
  keyboard pass, the three-device throttled-3G matrix, 320px/200%/forced
  colors, and an R2 bundle sign-off table.
- **Launch gate** — `docs/runbooks/r2-launch-checklist.md` row 12 requires the
  bundle beside the CNDP prior declaration and the 10/60 parrot table; the flip
  step names gates 1–12.
- **Tests** — `server/tests/test_r2_gates.py` pins the spec coverage, the
  announced-contract source hooks and both checklists' evidence requirements.

## Key Learnings

- `pnpm -r` includes the workspace root; the root scripts pass
  `--filter '!dalfk-ng'` to avoid recursing into themselves.
- pnpm 10 blocks lifecycle scripts by default; `onlyBuiltDependencies: [esbuild]`
  in `pnpm-workspace.yaml` is required or Vite cannot build.
- Both frontends pin `build.target` to `BROWSER_TARGET` in
  `packages/ui/src/browser-target.ts`. Never rely on Vite's default target.
- FastAPI settings use the `DALFK_` prefix and live in `server/app/config.py`.
- The media runner and monthly audit are disabled when
  `DALFK_ENVIRONMENT=test`, so tests never race a background poller.
- `pikepdf.Page.add_overlay` generates a random XObject resource name; the
  pipeline renames it and rewrites the `Do` invocation so re-ingesting the same
  PDF yields the same hash (idempotent cache-busted URLs).
- Pillow 13 deprecates `getdata()`; `watermark.py` prefers
  `get_flattened_data()` with a fallback.
- Staged uploads live outside the media volume by design: an unwatermarked
  source must never be publicly reachable (DR-1).
- Tailwind only scans the app root by default; workspace-package components need
  an explicit `@source` or their utilities are purged from the build.
- `--text-<name>--line-height` is the Tailwind v4 token form for paired
  font-size/line-height; Type scale names are `display` → `micro`.
- React Router's `prerender` accepts an async path function; with `ssr:false`
  every dynamic route listed there may use a build-time loader. Routes not in
  the list fall through to `__spa-fallback.html`, which Caddy does not serve.
- Caddy sorts mutually-exclusive `handle` blocks by matcher specificity, so
  `/api/internal/*` wins over `/api/*`; the deploy contract test also pins the
  textual order.
- The old placeholder builder is gone: `/srv/web-static` is owned solely by
  `deploy/builder/builder.mjs`, which prunes files the new build no longer
  emits (pagination pages can legitimately disappear when stock changes).
- RR7 prerender injects four kinds of inline script (context, stream,
  bootstrap, `requestAnimationFrame` timing). `script-src 'self'` silently
  disables all hydration; the Playwright gates could not see it because they
  serve the static volume directly. Always probe through Caddy for
  proxy-dependent behaviour.
- The app's startup queries `ingest_jobs`, so a fresh Compose volume cannot
  start the app before `alembic upgrade head`. Run migrations (and seeding) in
  one-off `compose run --rm --no-deps app …` containers before `up`.
- In this `ssr:false` build, `useFetcher().load("/catalog/page/2")` requests
  the existing `/catalog/page/2.data` payload (with `?_routes=…`); Caddy/the
  gate server ignore the query and serve the file. Unit tests that render a
  listing outside a router must not call `useFetcher` — `useInRouterContext`
  gates the interactive body and keeps the static fallback testable.
- The dev and production Caddyfiles now import one shared snippet
  (`deploy/caddy/site.caddy`). Caddy `import` is indentation-insensitive, but the
  contract tests' block regexes expect the snippet's directives to be tab-
  indented as if inside the site block — keep that indentation when editing.
- Docker Buildx evaluates `push: ${{ github.event_name == 'push' && ... }}` as a
  string boolean; the same step pushes on main and stays build-only on PRs.
  The Deploy workflow is a `workflow_run` of CI, so a failed gate blocks both
  the image push and the Ansible run.
- A create-only droplet playbook and a redeploy path can coexist: query the
  tagged droplet first, reuse it without modification, and abort only on a
  same-named droplet that is not tagged. The DO token's missing delete scope
  is the second, physical guard.
- `MediaKind` values are CHECK-constrained in SQLite. Adding `author_photo`
  required a batch table rebuild (Alembic `recreate="always"` + `op.f()` for
  final constraint names); a plain `ALTER` fails. Author photos share the
  pipeline but cannot reuse `catalog.set_media_path` — that gate requires the
  watermark, while a portrait is verified by reopening the stored image.
- A site-owned asset has no edition/author target. `ingest_jobs.site_asset_key`
  plus the `site_assets` table give it a durable destination without inventing
  a fake FK; `brand_photo` is the second non-watermarked kind (existence/decodability
  is the audit check). `/about`'s OG image is the pipeline's JPEG sibling, never
  the WebP — WhatsApp unfurls JPEG.
- `Settings.model_copy(update=…)` skips validation, so a test can put a plain
  string where a `SecretStr` is declared; `app.config.secret_value()` reads
  either without weakening production typing.
- The `jobs` table is kind-multiplexed (`email`, `push`), one poller per kind.
  They share `notify.claim_job`, whose `UPDATE … WHERE status = 'pending'`
  means two workers can never process one row.
- ntfy is published to from inside the compose network (`http://ntfy:80`) as
  the provisioned `orders` user; staff devices enroll their own revocable
  tokens instead of sharing the service credential.
- The 360px header has no spare room: adding a 44px control to the nav row
  wrapped it and broke the book page's fold contract. Keep the cart icon-only
  below `sm` and the nav `gap-x-2 sm:gap-x-5` — the fold suite is the guard.
- `BookCard` grew an `action` slot instead of importing app state, so the kit
  stays store-free (same pattern as `ThumbBar`'s click hooks).
- React 19's SSR output keeps camelCase `autoComplete` (not `autocomplete`);
  markup tests must assert the rendered spelling.
- The seed's first published edition can be out-of-print; checkout tests pick an
  `available` edition or the API rightly refuses the order.
- `/checkout` is a prerender-superset page, not a sitemap page: transactional
  pages get a static file and `robots: noindex` without entering the canonical
  list or the XML sitemap.
- A per-phone history window (`row_number() … rank <= limit + 10`) keeps the
  returning-customer block at two queries no matter how many cards the ledger
  has; each card then excludes itself in Python.
- `wa.me` needs the international number without a plus (`212…`), while the
  dialer wants the local digits; `apps/admin/src/lib/phone.ts` owns both.
- React Router's `<Link>` throws without a router context, so presentational
  admin pieces (the slip, the ledger) use plain `<a href="/admin/…">` and stay
  renderable by the static-markup unit tests.
- Print chrome belongs at the shell boundary (`print:hidden` on the header and
  skip link, `print:p-0` on `main`); the printable document only owns its own
  rules and print-safe borders (`print:border-ink`).
- A contact-tap beacon must never delay the conversation: fire it with
  `keepalive` inside `onClick` and let the anchor navigate (no
  `preventDefault`). The server derives the canonical path from an allow-list,
  so only a page key and a channel travel.
- The media-boundary guard treats any `.replace(` call as a possible file
  rename; build a new `datetime(...)` instead of `datetime.replace(...)` in
  non-media services (or the guard fails).
- Retention arithmetic is calendar months (`months_before`), never 730 days;
  a legal schedule must survive leap years.
- A blur-validated field inserts its error on mousedown, which can shift the
  submit button between Playwright's point calculation and the click; the
  keyboard test blurs first so the click lands on the button it measured.
- The R2 axe gate cannot rely on the sitemap alone: `/checkout` is `noindex`,
  so the spec lists it explicitly in both states with the persisted cart
  seeded before boot.

## Feature Development Quality Standards

**CRITICAL**: All new features MUST meet the following mandatory requirements before being considered complete.

### Testing Requirements

- **Minimum Coverage**: 85% code coverage ratio required for all new code
- **Test Pass Rate**: 100% - all tests must pass, no exceptions
- **Test Types Required**:
  - Unit tests for all business logic and services
  - Integration tests for API endpoints or main functionality
  - End-to-end tests for critical user workflows
- **Coverage Validation**: Run coverage reports before marking features complete:
  ```bash
  # Examples by language/framework
  npm run test:coverage
  pytest --cov=src tests/ --cov-report=term-missing
  cargo tarpaulin --out Html
  ```
- **Test Quality**: Tests must validate behavior, not just achieve coverage metrics
- **Test Documentation**: Complex test scenarios must include comments explaining the test strategy

### Git Workflow Requirements

Before moving to the next feature, ALL changes must be:

1. **Committed with Clear Messages**:
   ```bash
   git add .
   git commit -m "feat(module): descriptive message following conventional commits"
   ```
   - Use conventional commit format: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, etc.
   - Include scope when applicable: `feat(api):`, `fix(ui):`, `test(auth):`
   - Write descriptive messages that explain WHAT changed and WHY

2. **Pushed to Remote Repository**:
   ```bash
   git push origin <branch-name>
   ```
   - Never leave completed features uncommitted
   - Push regularly to maintain backup and enable collaboration
   - Ensure CI/CD pipelines pass before considering feature complete

3. **Branch Hygiene**:
   - Work on feature branches, never directly on `main`
   - Branch naming convention: `feature/<feature-name>`, `fix/<issue-name>`, `docs/<doc-update>`
   - Create pull requests for all significant changes

4. **Ralph Integration**:
   - Update .ralph/@fix_plan.md with new tasks before starting work
   - Mark items complete in .ralph/@fix_plan.md upon completion
   - Update .ralph/PROMPT.md if development patterns change
   - Test features work within Ralph's autonomous loop

### Documentation Requirements

**ALL implementation documentation MUST remain synchronized with the codebase**:

1. **Code Documentation**:
   - Language-appropriate documentation (JSDoc, docstrings, etc.)
   - Update inline comments when implementation changes
   - Remove outdated comments immediately

2. **Implementation Documentation**:
   - Update relevant sections in this @AGENT.md file
   - Keep build and test commands current
   - Update configuration examples when defaults change
   - Document breaking changes prominently

3. **README Updates**:
   - Keep feature lists current
   - Update setup instructions when dependencies change
   - Maintain accurate command examples
   - Update version compatibility information

4. **@AGENT.md Maintenance**:
   - Add new build patterns to relevant sections
   - Update "Key Learnings" with new insights
   - Keep command examples accurate and tested
   - Document new testing patterns or quality gates

### Feature Completion Checklist

Before marking ANY feature as complete, verify:

- [ ] All tests pass with appropriate framework command
- [ ] Code coverage meets 85% minimum threshold
- [ ] Coverage report reviewed for meaningful test quality
- [ ] Code formatted according to project standards
- [ ] Type checking passes (if applicable)
- [ ] All changes committed with conventional commit messages
- [ ] All commits pushed to remote repository
- [ ] .ralph/@fix_plan.md task marked as complete
- [ ] Implementation documentation updated
- [ ] Inline code comments updated or added
- [ ] .ralph/@AGENT.md updated (if new patterns introduced)
- [ ] Breaking changes documented
- [ ] Features tested within Ralph loop (if applicable)
- [ ] CI/CD pipeline passes

### Rationale

These standards ensure:
- **Quality**: High test coverage and pass rates prevent regressions
- **Traceability**: Git commits and .ralph/@fix_plan.md provide clear history of changes
- **Maintainability**: Current documentation reduces onboarding time and prevents knowledge loss
- **Collaboration**: Pushed changes enable team visibility and code review
- **Reliability**: Consistent quality gates maintain production stability
- **Automation**: Ralph integration ensures continuous development practices

**Enforcement**: AI agents should automatically apply these standards to all feature development tasks without requiring explicit instruction for each task.

## Legacy Data Location (Epic 3 — read before Stories 3.1–3.4)

- Legacy Django 2.0 (PostgreSQL) SQL dump: `legacy_backup/daralafak_2026_11_22_21_35_27.sql`
  (5.8 MB, 20 tables — `books_book`, `books_book_authors`, `authors_author`, `categories_category`,
  `publishers_publisher`, `physicalformats_physicalformat`, `series_serie`, `keywords_keyword`,
  `catalogues_catalogue`, plus Django auth/admin/session tables)
- Legacy media tree: `legacy_backup/media/` — `photos/` (4,866 files, organized by year) and
  `summaries/` (1,386 PDFs, organized by year)
- Stories 3.1/3.2 dry-runs and reconciliation MUST run against these real files.
  Do NOT fabricate synthetic dumps or fixture media for them — synthetic fixtures are only
  acceptable for unit tests of the pipeline itself.
- The `publishers_publisher` table is the source for the `published-by` / `distributed-for`
  attribution model (Story 1.4 / FR mapping).

## Harness Integrity (CRITICAL)

- NEVER modify `.ralph/ralph_loop.sh`, `.ralph/drivers/*`, `.ralph/lib/*`, or `.ralph/.ralphrc`
- These are the supervision harness, not project code — changing them removes your own guardrails
- If you believe the harness has a bug: STOP, report it in your status block, and continue your current story
- Exception already applied: the jq progress-file fix (commit 5efdbae) is verified and intentional — do not "improve" it further

## Self-Serve Recovery (Story 2.7)

- **Magic link** — `POST /api/auth/recovery/request` accepts an account name and
  always answers the same generic Arabic sentence. Only an active owner with a
  password hash and a stored `staff_accounts.email` gets a link; the plaintext
  token is never stored (SHA-256 hash + 15-minute expiry on the account row).
  `POST /api/auth/recovery/consume` redeems it once, clears the hash, and issues
  the normal signed session cookie. The SPA routes are `/admin/login` (recovery
  mode) and `/admin/recover?token=…`.
- **Email via the jobs table** — `services/notify.py` queues an `email` row in
  `jobs` and a background poller delivers it through the shop's SMTP mailbox
  with retry (3 attempts). Epic 5's parrot email leg reuses `queue_email` and
  the same worker. Settings are `DALFK_SMTP_*`, `DALFK_PUBLIC_ORIGIN`,
  `DALFK_EMAIL_POLL_SECONDS`; the worker is disabled under
  `DALFK_ENVIRONMENT=test` and driven manually in tests.
- **SSH fallback** — `deploy/scripts/reset_owner.sh` executes
  `python -m app.reset_owner` inside the app container: new Argon2id password,
  clears lock/failures, cancels pending links, optional `--disable-totp`, and a
  `change_log` row (`owner_credentials_updated`). The bilingual runbook is
  `docs/runbooks/owner-recovery.md`.
- **Staff lockout** — the Arabic lockout message now names the self-serve path:
  ask a manager to re-issue the QR (Story 2.6). No email dependency.
- **Bootstrap** — `python -m app.bootstrap_owner … --email owner@…` stores the
  recovery mailbox (the reset script can repair it with `--email`).
- **Tests** — `tests/test_owner_recovery.py` covers the emailed link (fake
  sender), single use, expiry, enumeration safety, SSH reset and the lockout
  copy; manager QR re-issue is covered by `tests/test_admin_accounts.py`.

## Legacy Import (Story 3.1)

`server/migration/import_legacy.py` reads the PostgreSQL dump directly (COPY
blocks, no restore), remaps every `books_book` row to one Book + one Edition,
and reports every skipped row with a reason.

```bash
# Dry run (default): parses and reports, touches no tables.
uv run --directory server python -m migration.import_legacy \
  --dump ../legacy_backup/daralafak_2026_11_22_21_35_27.sql \
  --report /tmp/legacy-dry-run.json

# Apply (idempotent; re-running matches the deterministic legacy-* keys).
uv run --directory server python -m migration.import_legacy \
  --dump ../legacy_backup/daralafak_2026_11_22_21_35_27.sql --apply
```

- **Mapping** — title verbatim (Arabic/French untouched), description, authors
  (M2M order), category, dimensions cm → mm (`24 × 17` → `170 × 240`), price
  MAD → integer centimes, pages, ISBN, print year (`date_published` → Jan 1),
  stock (`is_published` false → neutral draft; else `is_available` true →
  available, false → out of print).
- **Attribution** — our own imprints (names containing «دار الأفاق/الآفاق») →
  `published_by` with no name; any other publisher → `distributed_for` with its
  exact legacy name. Legal role defaults to doctrine (import cannot infer the
  search facet).
- **Identity** — deterministic natural keys: `legacy-<book id>` editions,
  `legacy-author-<id>`, `legacy-cat-<id>`. A re-run reports `alreadyPresent`
  instead of duplicating; apply is safe on a live database.
- **Report** — counts, planned/imported totals, `skipped` with reasons (empty
  list is explicit), reconciliation of active books/authors/categories against
  the DB, and a 50-book field-level spot check (title, price, stock, category,
  authors). Exit code is non-zero only when reconciliation fails.
- **Evidence** — tests run the real dump end-to-end: 2,100 books, 989 authors,
  306 categories, 100% reconciliation, 50/50 spot checks.
- Media stays Story 3.2 and canonical 301s Story 3.3; nothing in this pipeline
  copies media paths or fabricates URLs.

## Legacy Media Migration (Story 3.2)

`server/migration/import_media.py` walks the legacy dump's media fields
(`front_image`, `back_image`, `summary`) and feeds every file through the same
`services/media/jobs.ingest_media` path as the Scanner Bridge — validate →
watermark → hash-versioned store — never a parallel copy.

```bash
# Requires Story 3.1's catalog import first (editions keyed legacy-<id>).
uv run --directory server python -m migration.import_media \
  --dump ../legacy_backup/daralafak_2026_11_22_21_35_27.sql \
  --legacy-media ../legacy_backup/media --report /tmp/media-dry-run.json

# Full migration; add --limit N for a rehearsal (partial runs report a gap).
uv run --directory server python -m migration.import_media \
  --dump ../legacy_backup/daralafak_2026_11_22_21_35_27.sql \
  --legacy-media ../legacy_backup/media --apply
```

- **Dry run** (default) touches neither the DB nor the media volume. It reports
  source-present counts, every missing/unsafe/non-PDF asset with a reason, and
  planned per-kind totals. A full dry run of the real dump reports 2,100 front
  covers, 2,100 back covers, 1,257 summaries (3 are JPEGs, reported).
- **Apply** resolves each `legacy-<id>` edition, skips already-attached assets
  (idempotent re-runs), and records Arabic pipeline failures as skipped assets —
  never a stack trace. Missing catalog editions are reported by name.
- **Evidence** — reconciliation is per kind (`source == migrated +
  alreadyPresent + skipped`), `watermarksVerified` counts per-ingest checks, and
  a 100 % `audit.run_audit` sweep runs after apply. The report also carries the
  median stored summary size and fails the CLI when it exceeds 5 MB.
- **Real assets sanity** — a real-dump rehearsal (3 assets) stored watermarked
  files and passed the audit 3/3; the full-suite tests cover missing files,
  non-PDF summaries, unsafe paths, idempotent re-runs, NFR-8 and reconciliation.

## Legacy Author Photos & Bios (Story 1.14)

The legacy author table (`authors_author.photo` + `.description`) carries 70
portraits (all 70 files present) and 493 non-empty bios. Run the author importer
after the catalog import (and alongside the media migration):

```bash
# Dry run (default): verifies every referenced photo exists, reports missing
# files by id/path, and counts the bios; touches no table or file.
uv run --directory server python -m migration.import_authors \
  --dump ../legacy_backup/daralafak_2026_11_22_21_35_27.sql \
  --legacy-media ../legacy_backup/media --report /tmp/authors-dry-run.json

# Apply: sanitize + store bios, ingest portraits through the one pipeline.
uv run --directory server python -m migration.import_authors \
  --dump ../legacy_backup/daralafak_2026_11_22_21_35_27.sql \
  --legacy-media ../legacy_backup/media --apply
```

- **Report** — `sourceCounts` (989 authors, 70 photos, 70 files present,
  493 bios, 496 empty), `planned`, `migrated`, `alreadyPresent`, every skipped
  photo with a reason, `reconciliation` (`photos` 70/70, `bios` 493/493,
  `emptyBios` 496 empty), and the post-apply 100 % audit (`missing: 0`).
- **Bios** — `description` is stored as nh3 allow-listed HTML via
  `catalog.update_author_profile` (Script/style/event/inline-style stripped;
  plain text becomes one `<p>`). Empty legacy values stay `NULL`.
- **Portraits** — the distinct `MediaKind.AUTHOR_PHOTO` runs through
  `app/services/media/` (validation → metadata strip → 360/640/1024 WebP +
  1200 JPEG → hash-versioned store under `/media/authors/{id}/photo.{hash}`).
  **Only the seal stage is skipped by kind**; the stored image is reopened and
  verified, the `ingest_jobs` row carries `author_id`, and `media_ingested`
  records `watermark_applied: false, verified: true`.
- **Audit** — `media_audit.published_assets` now includes author photos; covers
  and summaries still require the watermark, portraits require existence and a
  decodable image. `media_check_failed` carries `author_id` for a missing photo.
- **Author page** — `author_detail` returns `bioHtml` (sanitized) and a 360px
  `photoUrl`; the page renders the portrait at a fixed 96px square,
  `loading="lazy"`, and the bio in `.book-description` typography. Photo-less
  authors keep the seal placeholder (919 of 989).
- **Evidence 2026-11-23** — real-dump apply: 70/70 photos migrated, 493/493
  bios stored, 496 empty bios stayed empty, 0 audit misses. `test_media_author_photos.py`
  and `test_import_authors.py` (including the real-dump test) cover the path.

## 301 Redirect Map & Canonical Validation (Story 3.3)

`server/migration/redirects_map.py` turns the legacy URL export into the
single-hop redirect set and checks every target against the built catalog.

```bash
# Generate deploy artifacts (default legacy URL pattern: /books/<id>/ for
# published books; pass --urls with the real Search Console/sitemap export).
uv run --directory server python -m migration.redirects_map \
  --dump ../legacy_backup/daralafak_2026_11_22_21_35_27.sql \
  --urls legacy-urls.txt

# Validate against the imported database/sitemap, then crawl a live site.
uv run --directory server python -m migration.redirects_map --dump ... --validate
uv run --directory server python -m migration.redirects_map --dump ... \
  --crawl-base-url https://shop.example
```

- **Artifacts** — `deploy/redirects/legacy-301.json` (source of truth) and
  `legacy-301.caddy` (exact-path `redir … 301` lines). `deploy/Caddyfile`
  imports the fragment and `compose.dev.yaml` mounts `./redirects` read-only at
  `/etc/caddy/redirects`. The map is regenerated from the dump plus the legacy
  URL export at cutover; the committed artifact covers the dump's published
  books (2,088 of 2,100; 12 drafts had no public legacy URL).
- **Single-hop by construction** — targets are computed from the Story 3.1
  deterministic `/books/{slug}` slug, never from the legacy path. Validation
  fails if a target is also a source, a target is not exactly one canonical
  book page, or the sitemap disagrees. Multiple legacy URLs may collapse onto
  the same canonical page (many-to-one is legitimate).
- **URL resolution** — id patterns (`/books/<id>/`, `/book/<id>`, `/livres/<id>`),
  Unicode/ASCII title slugs, and already-canonical URLs (counted, not
  redirected). Unknown, ambiguous or unpublished-book URLs are reported with a
  reason, never silently dropped.
- **Canonical validation** — every redirect target resolves through
  `listing.book_detail` with `canonicalPath == target` and appears in
  `listing.sitemap_paths`; the author set in the sitemap equals every author
  page (989/989 on the real dump). Book pages' structured data uses the same
  canonical path (Story 1.6/1.8 surfaces).
- **Crawl** — `crawl_redirects` issues one request per legacy URL with redirect
  following disabled and requires exactly `301` + the expected final Location;
  404/410/302 and chains are failures. The cutover rehearsal runs this against
  the deployed site (Story 3.4).
- **Evidence** — real-dump validation: 2,088 redirects, 2,088 canonical book
  targets, 989 author pages, 0 chains, 0 missing sitemap entries.

## Cutover Runbook & Admin Freeze (Story 3.4)

`deploy/scripts/cutover.sh` is the scripted, re-runnable cutover checklist:
`baseline → freeze → migrate → import → media → redirects → dns → crawl →
unfreeze`. It stops at the first failure, records the failed step, releases the
admin freeze, and writes an evidence bundle.

```bash
./deploy/scripts/cutover.sh run          # full cutover / rehearsal
./deploy/scripts/cutover.sh step import  # re-run one checkpoint
./deploy/scripts/cutover.sh status       # checklist state
./deploy/scripts/cutover.sh unfreeze     # release the freeze manually
```

- **Modes** — `CUTOVER_MODE=docker` (default; `docker compose exec app`) or
  `host` (rehearsal; `uv run` from `server/`). Environment, rehearsal command,
  and required inputs are in `deploy/scripts/cutover-checklist.md`; the
  bilingual runbook is `docs/runbooks/cutover.md`.
- **Admin freeze** — `python -m app.admin_freeze on|off|status` writes a
  sentinel at `DALFK_ADMIN_FREEZE_FILE` (default `../data/admin-frozen`;
  compose pins `/data/admin-frozen`). While present, every mutating admin route
  answers 423 with an Arabic message; catalog reads and sign-in stay available.
  `GET /api/admin/freeze-status` reports the state. A failed cutover step
  releases the freeze in a best-effort cleanup so the shop is never stranded.
- **Steps** — baseline requires the Search Console export (hash recorded;
  rehearsal can use the explicit manual bypass); import/media reuse Stories
  3.1/3.2 with reconciliation gates; redirects regenerates + validates the map
  (Story 3.3) and reloads Caddy; DNS is a recorded manual confirmation; crawl
  runs the full 301 crawl; unfreeze releases the sentinel.
- **Evidence** — `deploy/cutover-evidence/<UTC>/summary.json` plus
  `import.json`, `media.json`, `redirects.json`, `crawl.json`, and
  `baseline.txt` for the Epic 4 launch checklist.
- **Tests** — `tests/test_cutover.py` runs the whole host-mode rehearsal against
  a scratch DB, media volume and a local 301 server (import → 301 → crawl →
  evidence), and proves a mid-run failure halts, records `failed`, and releases
  the freeze. `tests/test_admin_freeze.py` covers the 423 gate and CLI.
