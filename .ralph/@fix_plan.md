# Ralph Fix Plan

## Stories to Implement

### The Five-Second Answer — Public Catalog Relaunch
> Goal: A visitor arriving from Google, a WhatsApp share, or a QR poster gets the complete answer on any book page — nine fields above the fold at 360×640 on weak 3G — and can browse the paginated catalog, follow one-tap edition links into the Edition Archive, look inside the watermarked summary, visit author pages, search grouped by legal structure, share links that unfurl cleanly, and browse the dated what's-new shelf. Story 1.1 is the mandated first implementation story. The epic carries the catalog schema + change-log substrate, the watermarking ingest pipeline, the design tokens + Phase 1–2 component kit, the event-triggered builder, and the blocking performance/a11y/no-JS gates. Developed against seed content; real catalog volume arrives with Epic 3.

- [x] Story 1.1: Repository Initialization via the Starter Commands
  > As a **developer on dalfk-ng**
  > I want **the composite scaffold initialized exactly per the architecture's starter commands, with the workspace, tooling floors, and CI skeleton in place**
  > So that **every subsequent story builds on the boring, documented foundation the Zero-Nephew future depends on**.
  > AC: Given a fresh clone of the repository, When the architecture's initialization commands run (`pnpm create react-router@latest apps/web`; `pnpm create vite@latest apps/admin -- --template react-ts`; Tailwind v4 via `@tailwindcss/vite` into `packages/ui`; `uv init --python 3.13 server` with `fastapi[standard]`, `sqlalchemy>=2.1`, alembic, python-multipart, opentelemetry-instrumentation-fastapi, and dev pytest/httpx/ruff), Then the workspace matches the architecture's tree (`apps/web`, `apps/admin`, `packages/ui`, `server/`, `deploy/`) and both `pnpm install` and `uv sync` succeed
  > AC: Given the public site app, When its build configuration is inspected, Then `react-router.config.ts` enables prerender with `ssr:false`, and Vite `build.target` is pinned to RRv7's documented browser floor (Chrome 71 / Safari 12.1 / iOS 12.2) — the Vite default is explicitly overridden, and admin builds inherit the same floor
  > AC: Given the server package, When `uv run uvicorn` starts the app factory, Then it serves a health route, loads `pydantic-settings` configuration, and fails fast on missing required settings
  > AC: Given `deploy/compose.dev.yaml`, When the local prod-like stack runs, Then app + Caddy + builder start together and serve a placeholder page over local TLS from the checked-in Caddyfile
  > AC: Given a push to `main`, When CI runs, Then lint (ruff + oxlint/eslint) → typecheck (tsc + pyright) → unit tests → multi-stage Docker build (Node stage builds both frontends into a slim uv-based runtime) all execute and pass on the skeleton
  > AC: Given `.env.example`, When read, Then every compose variable is documented with no secret committed, and the security-header set (HSTS, X-Content-Type-Options, Referrer-Policy, minimal Permissions-Policy, CSP, `X-Robots-Tag: noindex` on `/api` and `/admin`) is asserted by a CI test against the Caddyfile
  > AC: Given the NFR-15 browser floor and the pinned Vite build target (which downlevels syntax only — it adds no API polyfills), When the app runtime's floor mechanism is decided, Then it is named on the record: plugin-legacy-class core-web polyfills for post-ES2018 APIs in the app bundle (the pdf.js leg already carries its own via the 2.16 legacy pin), or the deliberate "prerender-first, interactivity enhanced" stance if the reference-device pass shows the floor holding without them — a decision, not an accident; React 18 is the documented fallback if React 19's runtime floor proves higher
  > Spec: specs/planning-artifacts/epics.md#story-1-1
- [x] Story 1.2: Catalog Schema, Change-Log Substrate & Seed Fixtures
  > As a **developer on dalfk-ng**
  > I want **the catalog-domain schema (books, editions, authors M2M, categories) plus the append-only `change_log` and `analytics_events` tables, under the naming convention with the acyclic relation rule enforced at save**
  > So that **every downstream capability — attribution, the what's-new shelf, Restock Radar, analytics — reads one substrate and nothing silently mutates**.
  > AC: Given a fresh database, When `alembic upgrade head` runs, Then `books`, `editions`, `authors`, `book_authors` (M2M), `categories` + relations, `change_log`, and `analytics_events` exist under the architecture's convention (plural snake_case tables, snake_case columns, `<singular>_id` FKs, `ix_<table>_<column>` indexes, adjective booleans) — and no unrelated tables (orders/staff arrive with their own epics)
  > AC: Given an edition's fixed retail price, When stored, Then it is integer centimes (7000 = 70.00 MAD); no float column exists anywhere near money
  > AC: Given a superseding relation that would create a cycle (A supersedes B while B supersedes A), When the save is attempted through the catalog service, Then it is rejected with a plain-language error and no row is written — the relation graph is enforced acyclic (FR-3)
  > AC: Given any catalog mutation through a service, When it commits, Then a `change_log` row exists with a past-tense event name (`edition_published`, `stock_changed`, …), `actor_id` (nullable until accounts exist; seed/automation writes as `system`), `occurred_at`, and a flat JSON payload — never embedded objects; a mutation without a log row is a test failure
  > AC: Given the development environment, When the seed script runs, Then a representative catalog loads repeatably: ≥ 30 books across categories, mixed Arabic/French titles, edition chains with successor relations, and all three stock states represented — the fixture set downstream stories' tests build on
  > Spec: specs/planning-artifacts/epics.md#story-1-2
- [x] Story 1.3: Watermarking Media Ingest Pipeline & Monthly Audit
  > As a **visitor**
  > I want **every published scan watermarked at ingest — before storage, zero manual steps, no staff bypass**
  > So that **the Filigrane Fortress holds from day one (DR-1) and the moat never leaks**.
  > AC: Given an uploaded image (JPEG/PNG/WebP ≤ 15 MB), When ingested, Then magic-byte content validation passes, Pillow strips metadata, resizes to the UX breakpoints, applies the seal watermark, and stores WebP + JPEG variants hash-versioned under `/media/books/{book_id}/cover-front.{hash}.webp` (the hash is the cache-buster, never a query string)
  > AC: Given an uploaded summary PDF (≤ 50 MB), When ingested, Then pikepdf parse-verification passes, the watermark is stamped on every page, the file is linearized, a Ghostscript downsampling pass brings served summaries toward the ≤ 5 MB median, and it is stored hash-versioned
  > AC: Given a malicious, corrupted, or oversized upload, When content sniffing or limits fail, Then the job is rejected with the Arabic plain-language error envelope (cause + next step; never a code, stack trace, or «حدث خطأ») and nothing is stored (NFR-10)
  > AC: Given an ingest job, When it runs, Then its status is visible in the `ingest_jobs` table (pending/processing/done/failed with retry), the runner process alone writes status while pool workers return results (one-writer discipline), and an interrupted job resumes or retries after restart without corrupting state
  > AC: Given any successfully ingested asset, When inspected, Then a `change_log` audit row records the ingest and an automated per-ingest check verifies the watermark is present — 100% at ingest, not a sample (NFR-8)
  > AC: Given the monthly audit job (`services/media/audit.py`), When its APScheduler trigger fires, Then a random 5% of published assets is checked for watermark presence and the result is logged for the admin status surface (Epics 2/4 consume it)
  > AC: Given any code path that could store a published scan, When audited, Then no route bypasses the pipeline — it is the only writer of the media volume
  > Spec: specs/planning-artifacts/epics.md#story-1-3
- [x] Story 1.4: Design Tokens, RTL Root & the Phase 1 Component Kit
  > As a **visitor**
  > I want **the Dar Al Afak visual language — seal-sampled maroon tokens, scholarly Arabic type, RTL-native layout, and the eight contract components**
  > So that **every page I open reads as a dignified official record and loads fast on my cracked Android**.
  > AC: Given `packages/ui`, When the token layer is inspected, Then the brand scale (brand-50…900 from the sampled `#BE1348`), ink/paper neutrals (`frame` documented decorative-only), semantic tokens (`stock-available/on-order/out`, success/warning/danger, focus), the type scale (display → micro), and the 4px spacing base live in Tailwind v4 `@theme` CSS as the single source of truth — and no component hard-codes a hex (lint-enforced)
  > AC: Given the root layout, When rendered, Then `<html lang="ar" dir="rtl">`, the skip-to-content link is the first focusable element, fonts are self-hosted subsets with `font-display: swap` and matched fallbacks, the decided preload set is named — Noto Naskh Arabic 700 (display title) + Noto Sans Arabic 600 (CTA/labels), with Naskh 400 and Sans 400 arriving via `swap` — and the measured compressed above-fold font payload is ≤ 45 KB; recorded fallback if measurement exceeds it: trim the preload set or explicitly re-baseline the sub-budget, with the ≤ 1 MB first-view gate (Story 1.11) always governing
  > AC: Given each Phase 1 component — RecordBlock, StockChip, AttributionLine, PriceTag, Seal, EditionPassport, BookCard, ThumbBar, When rendered across its spec'd states and variants, Then anatomy and behavior match the UX spec (e.g., StockChip never renders color-only — always label + icon, and out-of-print always renders with its successor next step; ThumbBar is a `<nav aria-label>` with 56px targets, primary/secondary/tertiary hierarchy, and safe-area insets; EditionPassport renders all four states incl. `unlinked` — archive line without a broken anchor)
  > AC: Given each component, When its source is inspected, Then a co-located `strings.ts` carries its Arabic strings — an inline Arabic literal fails the lint rule (NFR-18)
  > AC: Given the component suite's CSS, When audited by the CI check, Then logical properties only — a physical-direction utility (`ml-`, `pr-`, `left-`) is a blocking failure
  > AC: Given any token-dependent surface, When contrast is re-measured, Then the spec'd ratios hold: brand-500 on paper 6.22:1, ink 17.40:1, stock tokens ≥ 5.02:1, focus ring 2px `ink` with 2px offset — never the brand color alone
  > Spec: specs/planning-artifacts/epics.md#story-1-4
- [x] Story 1.5: Builder, Internal API & the Browsable Catalog
  > As a **visitor**
  > I want **catalog and category pages complete in the initial HTML — paginated, filterable by stock, indexable, fast**
  > So that **I can browse the whole catalog on weak 3G and Google crawls everything**.
  > AC: Given the builder container, When a catalog event lands (publish / unpublish / stock change / ingest complete), Then a debounced `react-router build` runs against the live DB through `/api/internal/*` (read-only, compose-network-only, never exposed by Caddy) and writes the static volume Caddy's `file_server` serves — the decided server of record for web-static and media; FastAPI stays API + admin only — one implementation of each query in Python, no TS-side SQL
  > AC: Given catalog, category, and author listing pages, When rendered, Then each lists its books paginated ≤ 24/page as a BookCard grid — 2-up @360px, 3-up @640px (24px gutters), 4-up @1024px+ (12-column grid, 1200px content cap) — and the stock-state filter returns correct sets
  > AC: Given any listing page, When loaded with JavaScript disabled, Then full content — cards, stock chips, prices, pagination links — is present in the initial HTML
  > AC: Given rebuilt pages, When fetched, Then hashed assets carry immutable `Cache-Control`, HTML carries short-TTL/ETag, and a publish or stock event is reflected publicly within the rebuild window (~1–3 min at catalog size — FR-12's freshness contract)
  > AC: Given the site root, When crawled, Then the XML sitemap lists canonical URLs, every public route carries a canonical link, and the legacy pink breadcrumb renders RTL-mirrored with the legacy path structure
  > AC: Given an empty category, When visited, Then an honest empty state appears — a dated statement plus a browse CTA, never a blank area
  > Spec: specs/planning-artifacts/epics.md#story-1-5
- [x] Story 1.6: The Book Page — the FR-2 Contract & Edition Truth
  > As a **visitor on a phone (Youssef on weak 3G / Maître Benkirane between meetings)**
  > I want **the full answer — nine fields above the fold, edition truth one tap deep, and an honest order path**
  > So that **I know what this book is, which edition is current, and how to get it — without scrolling or calling**.
  > AC: Given a seeded book page at 360×640, When the fold-contract suite (`test_book_page_fold_contract_360x640`) runs a field-by-field check, Then all nine FR-2 fields — title, cover, author(s), edition number, print date, stock state, fixed retail price, publisher attribution, order path — sit above the fold, verified across the 50-title fixture set
  > AC: Given the same page at every larger breakpoint (400px micro-grid → 1024px two-column with sticky action rail → 1280px content cap), When re-measured, Then the contract still holds — no breakpoint hides a fact the 360px view shows, and the DOM reading order is identical between mobile and desktop
  > AC: Given a current edition's EditionPassport, When rendered, Then the seal badge «الطبعة الحالية» shows and no successor link appears
  > AC: Given a superseded edition, When its page renders, Then the non-current badge «غير محدّثة», a working one-tap successor link, and the dated archive line («القانون كما كان عليه في [عام]») appear — it is never presented as current (FR-8)
  > AC: Given a superseded edition whose successor relation is missing, When its page renders, Then the archive line renders without a link — never a broken anchor
  > AC: Given the attribution field, When rendered, Then the AttributionLine distinguishes «صدر عن دار الأفق» from «نُشر لـ [X]» per the stored attribution kind
  > AC: Given the ThumbBar in R1 (pre-cart), When used, Then the primary action presents the order path as a request — shop phone (`tel:`) and WhatsApp tap-to-chat — with plain "we confirm by phone/WhatsApp" framing (DR-4); no surface implies payment or instant fulfillment
  > AC: Given a printed book page, When a staff member prints it, Then the print stylesheet renders the Edition Passport as a bordered monochrome record (seal black on white) with page chrome dropped
  > Spec: specs/planning-artifacts/epics.md#story-1-6
- [x] Story 1.7: Look Inside & the Inspectable Book
  > As a **visitor**
  > I want **to judge the physical book before deciding — flip the jacket, read the watermarked summary, and read the publisher's description properly typeset**
  > So that **I never order a book I couldn't inspect**.
  > AC: Given a book with a jacket pair, When the cover image is tapped, Then the JacketPairViewer opens full-screen (front / back / extra shots, swipe, pinch-zoom, counter «٢ / ٣»); Escape or close dismisses it and restores the exact scroll position and focus to the trigger; a failed image load keeps its fixed aspect ratio (no layout shift)
  > AC: Given a book with a summary scan, When «انظر داخله» is tapped, Then the SummaryReader opens in-page — pdf.js 2.16.x legacy pin inside the sandboxed iframe (strict sandbox attributes + CSP), serving the already-watermarked PDF at page 1 — reachable in ≤ 2 taps from the book page, with a quieter second link at the end of the description
  > AC: Given a book with no summary, When the page renders, Then the look-inside action is simply not rendered (no dead button); given a failing PDF, a plain-language error plus phone fallback appears
  > AC: Given the DescriptionPanel, When the WYSIWYG description renders, Then it is sanitized server-side by nh3 against the allow-list (`p ul ol li strong em br a[href]`), scoped to `.book-description`, and the XSS-fixture suite (`test_description_sanitizer_xss_fixtures`) passes — `script`, `style`, event handlers, `iframe`, `object`, and inline `style` stripped (NFR-10)
  > AC: Given the panel's typography, When read, Then it carries its own RTL type scale, a 60–70 character measure, correct-side list markers, and no mid-word-truncated French strings; absent description → no panel; plain text → a single styled paragraph
  > AC: Given both full-screen overlays (JacketPairViewer and SummaryReader), When keyboard-tested, Then `role="dialog"`, `aria-modal`, focus trap, inert background, and focus/scroll restoration all pass — the WCAG 2.1 dialog pattern (the CartSheet in Story 5.4 will reuse this exact pattern)
  > Spec: specs/planning-artifacts/epics.md#story-1-7
- [x] Story 1.8: Author Pages & the Share/SEO Surfaces
  > As a **law professor who shares links (and every visitor who forwards one)**
  > I want **dignified author pages and links that unfurl beautifully in chat**
  > So that **sharing becomes distribution and authors promote their own pages**.
  > AC: Given an author with ≥ 1 book, When their page is visited, Then photo, bio, and all works with their editions are listed (BookCard grid with the same responsive discipline: 2-up / 3-up / 4-up) at a canonical shareable URL — every author in the catalog has a page (FR-5)
  > AC: Given an author page, When loaded with JavaScript disabled, Then full content is present in the initial HTML
  > AC: Given any book or author page, When its head is inspected, Then a unique Arabic title + meta description (server-derived plain-text excerpt — never raw WYSIWYG), `og:image` = the cover's JPEG variant (WhatsApp-safe), Twitter cards, and the Seal favicon render
  > AC: Given a shared book link, When pasted into WhatsApp on the Android and iOS reference devices, Then the preview unfurls with cover + Arabic title + author on both platforms (FR-7 verified)
  > AC: Given a book page, When its structured data is inspected, Then edition-aware schema (edition number, print date) is present for SERP snippets
  > Spec: specs/planning-artifacts/epics.md#story-1-8
- [x] Story 1.9: Legal-Structure Search
  > As a **practitioner**
  > I want **search results grouped the way the law is structured — the code, its commentaries, related doctrine**
  > So that **I see the structure of the law, not a score**.
  > AC: Given the FTS5 index, When built over the catalog, Then unicode61 tokenization + Arabic normalization (tashkeel stripped, alef forms folded) apply at both index and query time — «القانون» matches «القانونُ» and folded alef variants
  > AC: Given an exact-match Arabic query for a code, When submitted through the header field (expanding full-width on tap on mobile; query in the URL, shareable and crawlable), Then `/api/search` returns results grouped by legal-structure facet with labeled sections + counts (the code, its commentaries, related doctrine) (FR-6)
  > AC: Given the full migrated-scale catalog at 100 concurrent users, When the search path is load-tested, Then p95 ≤ 1 s (NFR-5 — measured result recorded as an Epic 4 launch-checklist item)
  > AC: Given a query with no results, When the results page renders, Then the empty state echoes the query («لا نتائج لـ "…"»), offers 3 category links plus a browse CTA, and is announced via `role="status"`
  > AC: Given the search rate limit, When 60 requests/min/IP is exceeded, Then excess requests are throttled gracefully, never a crash or a CAPTCHA
  > Spec: specs/planning-artifacts/epics.md#story-1-9
- [x] Story 1.10: The What's-New Shelf
  > As a **returning bookshop owner (Haj Larbi)**
  > I want **a dated what's-new listing of the latest editions and restocks — bounded, honest, always current**
  > So that **I can plan a restock without an account or a phone call**.
  > AC: Given `change_log` events (`edition_published` + `stock_changed` → available), When the shelf renders, Then entries are dated, newest first, bounded to the last 30 days, each showing the book's current honest stock state, each one tap from its book page
  > AC: Given the home page, When visited, Then the shelf sits on it, prerendered and indexable like the rest of the catalog; given any catalog or category page, the shelf is reachable in one tap
  > AC: Given a change older than 30 days, When the shelf renders, Then it is excluded — the window is honored (the R3 Restock Radar's full-history read is deliberately a different, later surface)
  > AC: Given no changes within 30 days, When the shelf is visited, Then the honest empty state («لا إصدارات جديدة في الثلاثين يومًا الأخيرة») plus a browse CTA appears
  > AC: Given desktop breakpoints, When the shelf renders at 640px / 1024px+, Then it follows the grid discipline (3-up / 4-up) within the home layout
  > AC: Given a new edition publish or a stock return to available, When the debounced rebuild completes, Then the shelf reflects it in the same freshness window as the catalog
  > Spec: specs/planning-artifacts/epics.md#story-1-10
- [x] Story 1.11: Performance, Accessibility & No-JS Gate Hardening
  > As a **visitor on a cracked 2016-era Android — including screen-reader users**
  > I want **every public page fast, accessible, and complete without JavaScript — enforced as a blocking gate**
  > So that **dignity holds on my device, whatever it is**.
  > AC: Given a pull request touching public surfaces, When CI runs, Then the blocking gates pass or the merge is refused: Lighthouse mobile ≥ 90 (home, catalog, and the 10 most-visited book-page fixtures), LCP ≤ 2.5 s under simulated mobile throttling, and a ≤ 1 MB compressed first-view network capture on those pages (NFR-1/2/3 as mechanical law)
  > AC: Given all public routes, When the axe-core Playwright suite runs, Then zero critical violations (NFR-14 automated gate)
  > AC: Given the 100 most-visited seeded URLs, When the scripted no-JS crawl runs, Then complete HTML — title, cover, stock, edition fields — is present on every URL (NFR-16 launch evidence; the crawl is scheduled monthly from here)
  > AC: Given the fold-contract suite, When run at 360×640 and at every larger breakpoint, Then the FR-2 field check passes at all sizes — the contract never regresses on the way up
  > AC: Given the three reference devices (2016-era Android, modern Android, recent iPhone) on a throttled-3G profile, When the manual pass runs, Then pages are fully functional and the field check passes on-device — including an explicit hydration smoke check on the iOS 12 reference device: the app's interactivity (cart badge, overlay open, search field) comes alive after the prerendered paint — the checklist is recorded for release sign-off (NFR-15)
  > AC: Given the Arabic screen-reader pass, When VoiceOver (iOS Safari) and TalkBack (Android Chrome) traverse home, book, and author pages, Then interactive elements announce outcome-named Arabic labels, the StockChip announces its full state («نفدت — طبعة 2024 متوفرة»), the Edition Passport reads as one coherent lineage string, and focus order follows the RTL reading order
  > AC: Given reflow and forced-colors checks, When run at 320px width, 200% zoom, and Windows High Contrast, Then no horizontal scrolling and no meaning lost — labels and icons carry every state independently
  > Spec: specs/planning-artifacts/epics.md#story-1-11
- [x] Story 1.12: CSP & Hydration Repair
  > > **Added 2026-11-23 — sprint change proposal** (owner-discovered blocker: Caddy's CSP blocked RR7's inline hydration scripts site-wide; see sprint-change-proposal-2026-11-23.md).
  > HARD GATE: lands before any interactive public story (1.15/1.16), before Epic 5, and before the flip (Story 4.6).
  > As a **visitor on any device**
  > AC: Given the amended architecture decision (Transport & security headers, 2026-11-23), When the Caddy CSP is emitted in `deploy/compose.dev.yaml` and the production config templates, Then `script-src` carries `'unsafe-inline'` beside `'self'` with a dated justification comment, and every other directive is byte-identical to today's
  > AC: Given the Story-1.1 CI security-header test, When it runs, Then it asserts the amended policy set — the assertion is updated, never deleted
  > AC: Given the dev stack with real Caddy, When the headless probe (Playwright, the existing local pattern) loads `/search/?q=القانون`, Then book-result links render (> 0), the console records zero CSP violations, the mobile menu toggles, and the JacketPairViewer opens showing the back cover
  > AC: Given any prerendered public page, When hydration completes, Then interactivity works (overlay open, search focus, menu)
  > AC: Given the admin SPA served through Caddy under the amended policy, When the owner signs in and navigates, Then no new console errors appear
  > Spec: specs/planning-artifacts/epics.md#story-1-12
- [x] Story 1.13: Compose-Smoke E2E Through Real Caddy
  > > **Added 2026-11-23 — sprint change proposal.** Closes the CI-blindness class (three strikes: Docker pair, 301 pattern, CSP — each passed CI while broken behind Caddy).
  > As a **the team**
  > I want **CI to test through the real Caddy stack**
  > AC: Given `deploy/scripts/compose-smoke.sh`, When run, Then it boots the real Compose stack (Caddy + app + builder) against a seeded data volume and executes the Playwright hydration probe of Story 1.12 (search links > 0, zero CSP errors, jacket viewer, mobile menu), exiting non-zero with the console log attached on failure
  > AC: Given CI, When the workflow runs, Then a blocking job executes compose-smoke against built images — a Caddy regression fails the build
  > AC: Given the script header, When read, Then it names the three strike-class bugs it exists to catch (the validate-against-the-real-stack lesson made mechanical)
  > AC: Given the runtime budget, When measured, Then the smoke completes in ≤ 5 minutes
  > Spec: specs/planning-artifacts/epics.md#story-1-13
- [x] Story 1.14: Author Photos & Bios
  > > **Added 2026-11-23 — sprint change proposal** (Ledger ④; verified scope: 70/989 photos — all 70 files present in `legacy_backup/media/` — and 493/989 non-empty bios).
  > As a **visitor and a sharing author**
  > I want **author pages carrying the photos and bios the legacy site already had**
  > AC: Given the importer, When it runs against the dump, Then `photo` and `description` map to the author's `photo_path` and `bio`; the 70 referenced photo files are verified to exist before ingest — a missing file is reported, never silent
  > AC: Given author portraits are not covers, When they enter the media pipeline, Then they flow through the ONE pipeline's validation + resize stages as a distinct media kind without the seal watermark, with audit rows written (DR-1's one-pipeline invariant preserved; only the watermark stage is skipped by kind)
  > AC: Given the run report, When reconciliation prints, Then 70/70 photos and 493/493 non-empty bios reconcile 1:1; empty legacy values stay empty in the data
  > AC: Given legacy bios may carry legacy markup, When stored, Then they are nh3-sanitized against the description allow-list
  > AC: Given an author page, When rendered, Then the photo shows at fixed aspect (lazy-loaded) and the bio in the description typography; the 919 photo-less authors keep the existing placeholder behavior
  > AC: Given the NFR-8 audit, When it runs over the migrated set + 70 new assets, Then 0 missing / 0 unwatermarked-cover exceptions
  > Spec: specs/planning-artifacts/epics.md#story-1-14
- [x] Story 1.15: Infinite Scroll
  > > **Added 2026-11-23 — sprint change proposal** (Ledger ⑤; depends on Story 1.12).
  > As a **visitor browsing the catalog on a phone**
  > I want **long listings to keep loading as I scroll**
  > AC: Given a catalog/category/author listing, When the sentinel enters the viewport, Then the next page is fetched from the existing pagination data and appended as BookCards with an honest loading indicator, and the URL updates via `pushState`
  > AC: Given JavaScript disabled, When any listing is crawled, Then pagination links remain complete in the initial HTML (NFR-16 unaffected — this is an enhancement, not a replacement)
  > AC: Given appended results, When a screen reader listens, Then an `aria-live` region announces the addition politely; focus order and scroll restoration on Back remain correct
  > AC: Given the performance gates, When compose-smoke + Lighthouse run, Then LCP/p95 budgets still pass
  > Spec: specs/planning-artifacts/epics.md#story-1-15
- [x] Story 1.16: Search Autocomplete
  > > **Added 2026-11-23 — sprint change proposal** (Ledger ⑥; depends on Story 1.12).
  > As a **practitioner who types a few letters and expects the book**
  > I want **suggestions as I type**
  > AC: Given `GET /api/suggest?q=…`, When queried, Then it returns top 5 books + 3 authors with the same Arabic normalization as search; p95 ≤ 100 ms measured
  > AC: Given typing in the search box, When requests fire, Then they are debounced (~250 ms) and superseded requests are aborted via `AbortController` — no zombie UI updates
  > AC: Given the suggestion popup, When used, Then it implements the RTL WCAG combobox pattern (`aria-expanded`, `aria-activedescendant`, arrow keys, Escape closes, focus returns to the input)
  > AC: Given Enter or a tapped suggestion, When activated, Then navigation goes to `/search/?q=…` (book suggestion → book page); with JS disabled, Enter still submits the search form
  > AC: Given the anti-abuse table, When tuned, Then `/api/suggest` gets its own 300/min/IP limit (60/min/IP is too tight for typing); `/api/search` keeps 60/min/IP
  > Spec: specs/planning-artifacts/epics.md#story-1-16
- [x] Story 1.17: The About Page — the Company's Own Trust Surface
  > > **Added 2026-11-23 — owner request during the pre-Epic-4 accompaniment session.** > No FR in the PRD covers it (the gap that let it slip); the legacy `daralafak.com/about` > is a ranking, trust-bearing page the Story-3.1 301 map does **not** cover (that map is > book URLs only).
  > Complementary, not duplicative, with FR-30 (Epic 6): the > Publish-With-Us inquiry path links to this page instead of re-explaining the company.
  > As a **visitor who has never heard of دار الآفاق المغربية**
  > AC: Given `GET /about` with JS disabled, When the page serves, Then it carries the legacy content ground-truthed against `daralafak.com/about` (Lesson E: the legacy page is the authority, never memory) — the company description (founded 1990), رؤيتنا, رسالتنا, خدماتنا, قيمنا — complete in the initial HTML, Arabic RTL, WCAG AA
  > AC: Given the public chrome, When any public page renders, Then the main nav offers «عن الدار» one tap away and the footer links /about alongside the other surfaces
  > AC: Given SEO preservation, When the builder runs, Then /about is prerendered and listed in the sitemap (canonical `/about`, own title + Arabic meta description) — the legacy URL survives the 4.6 cutover with no redirect needed
  > AC: Given the legacy page's images (the books photo), When migrated, Then they flow through the media pipeline like every other asset (watermark invariant is for book assets; the brand photo keeps its pipeline provenance)
  > AC: Given the standing gates, When CI runs, Then the page passes the same no-JS, a11y and performance-budget gates as every public route (it adds no JS; it ships no new fonts)
  > Spec: specs/planning-artifacts/epics.md#story-1-17
### The Five-Minute Edition — Frictionless Admin & Named Staff Accounts
> Goal: Chafika or Mohcine signs in as themselves with a 6-digit authenticator code and gets a new edition live in one sitting — clone the previous edition, shoot the jacket pair on the office phone, drop the summary scan into the Scanner Bridge, review the watermarked preview, publish — every change attributed, every form Arabic-first RTL, every stock state honest. The boss and the uncle manage helper accounts through a single `can_manage_users` flag; every lockout recovers self-serve with zero developer involvement. FR-13 is split into three stories: sign-in (2.1), account management (2.6), recovery (2.7).

- [x] Story 2.1: Named Staff Accounts & TOTP-Only Sign-In
  > As a **staff member (Chafika or Mohcine)**
  > I want **to sign in to the admin as myself with just my account name and a 6-digit Google Authenticator code**
  > So that **I never memorize or write down a password, and every change I make is attributed to me**.
  > AC: Given the Alembic migration for this story, When it runs, Then `staff_accounts` exists (account name, TOTP secret, `is_active`, `can_manage_users`, and — for the owner only — an Argon2id password hash); no roles/permissions table exists anywhere in the schema
  > AC: Given a new staff account, When it is created, Then pyotp issues a per-account TOTP secret and `qrcode` renders the enrollment QR for Google Authenticator; no staff password field is settable anywhere
  > AC: Given the login form, When a staff member submits account name + current 6-digit code, Then pyotp verifies within the accepted window and a server-side-signed session cookie is issued (HttpOnly, `Secure`, `SameSite=Strict`, ~12 h sliding expiry); no staff password prompt exists on any route; no JWT is used anywhere
  > AC: Given 10 consecutive failed attempts on one account, When the next attempt arrives, Then the account is locked for 5 minutes with a plain Arabic message, independent of the login rate limit (5/min/IP via slowapi)
  > AC: Given the owner bootstrap script, When run once on a fresh deployment, Then the boss account exists with an Argon2id password + `can_manage_users`, optionally TOTP-enrolled; he signs in with password (+ code if enrolled)
  > AC: Given any authenticated mutation through a service, When it commits, Then `change_log.actor` carries the acting account — verified by an automated test on a representative mutation; a mutation without an attributed row is a test failure (FR-13's attribution clause, wired from day one)
  > Spec: specs/planning-artifacts/epics.md#story-2-1
- [x] Story 2.2: Admin Framework & Arabic RTL Shell
  > As a **staff member**
  > I want **a calm Arabic-RTL admin home with the catalog list — big targets, stable geometry, no dashboard cosplay**
  > So that **I can work the catalog on the counter tablet in my own language**.
  > AC: Given the admin SPA (react-router declarative mode, served at `/admin/`), When an unauthenticated user opens a protected route, Then they are redirected to the login route; authenticated routes render the RTL shell
  > AC: Given the books list, When it loads, Then server state flows through router loaders / explicit fetch hooks — never copied into Zustand (architecture law) — and skeleton loading states match final geometry exactly (no layout jump; a refresh never flashes loading over existing rows)
  > AC: Given the shell, When inspected, Then admin landmarks and Arabic labels render RTL, interactive targets are ≥ 56px per the UX spec, and no charts, widgets, or RBAC trees exist anywhere (anti-pattern guard)
  > AC: Given navigation, When a surface's epic has not shipped (ledger, stats), Then no dead links render — nav entries appear only as their stories land
  > AC: Given an API error, When one arrives, Then the envelope's Arabic plain-language message renders — never a raw code or stack trace
  > Spec: specs/planning-artifacts/epics.md#story-2-2
- [x] Story 2.3: Book/Edition Editor — RTL Forms, Stock States & Publish
  > As a **staff member**
  > I want **to edit a book in Arabic-first RTL forms with autocomplete-first pickers and honest stock states**
  > So that **catalog work takes minutes, not ceremony, and the public page never lies**.
  > AC: Given the editor form (react-hook-form wrapping React Aria fields), When an Arabic field takes focus, Then it defaults RTL; French/Latin catalog fields carry `dir="ltr"` on their own element, never truncated mid-word
  > AC: Given the author / category / relation pickers, When an existing entity is selected, Then no create-entity dialog opens — autocomplete-first (FR-11); creating a brand-new entity is a deliberate, separate affordance never required mid-selection
  > AC: Given the stock control, When a state is set (available / out of stock / out of print), Then the public page reflects it on next load within the rebuild window, and an out-of-print page shows its successor link when one exists (FR-12)
  > AC: Given the publish action, When a draft is published, Then the event writes `change_log` (actor + `edition_published`) and triggers the debounced rebuild; unpublish returns the book to draft, reversibly
  > AC: Given any editor mutation, When committed, Then attribution and audit rows exist per the 2.1 spine
  > AC: Given a failed save, When validation errors render, Then every field is preserved, errors appear beneath their fields in Arabic per the UX form rules, and submit is re-enabled (never stuck disabled)
  > Spec: specs/planning-artifacts/epics.md#story-2-3
- [x] Story 2.4: Clone-to-New-Edition
  > As a **staff member (a new edition just arrived from the printer)**
  > I want **to clone the previous edition into a new draft carrying everything that stays true**
  > So that **a new edition is live in minutes — nothing orphaned, nothing wrongly inherited**.
  > AC: Given a published book, When «نسخة جديدة» (clone) is invoked, Then a draft edition is created carrying authors, category, dimensions, and relation context for editing — zero orphan fields (FR-9)
  > AC: Given the fresh clone, When inspected, Then its stock state is neutral («غير محدّث») — never the old edition's availability
  > AC: Given publication of the clone, When it commits, Then the relation graph is recomputed: the new edition inherits the predecessor and the old edition is marked superseded — never the reverse — and the acyclic rule holds (Story 1.2's enforcement)
  > AC: Given the old edition's public page, When the rebuild completes, Then it shows the non-current badge and the one-tap successor link (composing Story 1.6's behavior)
  > AC: Given the clone flow, When run end-to-end with 2.5's capture and ingest, Then the combined path meets SC-3's < 5-minute bar, timed per NFR-12's protocol in Story 2.5
  > Spec: specs/planning-artifacts/epics.md#story-2-4
- [x] Story 2.5: Scanner Bridge Ingest UI & Jacket-Pair Capture
  > As a **staff member**
  > I want **to shoot the front and back covers on the office phone and drop the summary scan into the Scanner Bridge — with the watermark applied before my eyes**
  > So that **ingest is one gesture, the moat is sealed with zero manual steps, and I can see the watermark before publishing**.
  > AC: Given the admin open in the office phone's browser, When the jacket-pair capture is used, Then front and back covers shoot one screen each (point, confirm, done — like adding a photo to a chat) and upload through the Epic-1 ingest pipeline
  > AC: Given the Scanner Bridge drop-zone, When a summary scan is dropped, Then the job enters `ingest_jobs`, progress shows «جارٍ المعالجة…», and completion shows the watermarked preview — the watermark is visible before publish (FR-10)
  > AC: Given a rejected upload (oversize, wrong type, or corrupt), When it fails, Then the Arabic error states cause and next step («الملف أكبر من 15 ميغابايت. صوّره من جديد أو اختر ملفًا أصغر.»); the staff member's work is preserved and no stack trace appears (NFR-10)
  > AC: Given the ingest jobs surface in the admin, When jobs run, Then status and retry state are visible per job, restart-safe per Story 1.3
  > AC: Given the full new-edition journey (clone → capture → ingest → review → publish), When timed per NFR-12's protocol — each staff member, 3 editions, Then every trial completes in < 5 minutes with zero developer steps (SC-3; evidence recorded for R1 sign-off)
  > Spec: specs/planning-artifacts/epics.md#story-2-5
- [x] Story 2.6: Account Management via the Manager Flag
  > As a **flagged manager (the boss or the uncle)**
  > I want **to add helper accounts, deactivate them, and re-issue authenticator QRs when phones are lost**
  > So that **delegation is explicit and every account action is on the record — with no permission machinery anywhere**.
  > AC: Given an account holding `can_manage_users` (the boss and the uncle per FR-13), When the user-management screen opens, Then accounts can be created (name + enrollment QR rendered at creation) and deactivated
  > AC: Given a non-flagged staff account, When the user-management route is attempted, Then it is unavailable — the flag is the only gate; an automated UI-absence test verifies no roles/permissions UI exists anywhere in the product
  > AC: Given a staff member's lost phone, When a manager re-issues the enrollment QR for that account, Then the old secret is invalidated (the old 6-digit code no longer verifies) and the action is logged (`user_created` / `user_deactivated` / `totp_re_issued` with the acting manager as actor)
  > AC: Given any account-management mutation, When committed, Then `change_log.actor` records the acting manager (FR-13's attribution on account actions)
  > AC: Given helper accounts created later (e.g., new back-office help), When they sign in, Then they hold identical working permissions minus the flag — the named roster scales exactly as FR-13 specifies
  > Spec: specs/planning-artifacts/epics.md#story-2-6
- [x] Story 2.7: Self-Serve Recovery — Magic Link & SSH Fallback
  > As a **the owner (or a staff member who lost a phone)**
  > I want **every lockout recoverable without a developer — the owner via email or one command, staff via a manager's QR**
  > So that **access never depends on anyone outside the shop**.
  > AC: Given a locked-out owner, When he requests recovery from the login screen, Then a single-use, short-lived magic link is emailed and signing in through it restores access — no developer involved
  > AC: Given the SSH fallback, When the documented one-command script in `deploy/scripts/` is run on the server per the bilingual runbook, Then the owner's credential is reset — script and documentation live in the repo (the PRD's documented one-command fallback)
  > AC: Given SMTP configuration, When set via pydantic-settings (`.env`), Then the email service sends through the shop's existing mailbox with retry via the jobs table — the same service Epic 5's parrot email leg reuses, built once here
  > AC: Given a locked-out staff member (attempt lock or lost phone), When the lockout message displays, Then it states the self-serve path in Arabic: ask a manager to re-issue the QR (Story 2.6) — no email dependency, no developer vocabulary
  > AC: Given all recovery paths, When exercised in acceptance tests, Then each completes owner-run: magic link, SSH script, and manager QR re-issue — SC-4's zero-developer bar holds
  > Spec: specs/planning-artifacts/epics.md#story-2-7
### The Seamless Inheritance — Legacy Migration & SEO Preservation
> Goal: The owner moves the legacy Django catalog into the new system without losing a record, a media asset, or a Google ranking: the import remaps books-as-unique-editions with 100% record-count reconciliation and a dry-run report that lists every skipped row; every cover and summary migrates through the watermarking ingest pipeline; a validated single-hop 301 map covers every legacy book URL; and the cutover runbook is scripted, checklisted, and rehearsed end-to-end before the live execution in Epic 4.

- [x] Story 3.1: Legacy Data Import Pipeline
  > As a **the owner (J-9, migration cutover)**
  > I want **the legacy SQL dump remapped into the new books-as-editions schema with a dry-run report that hides nothing**
  > So that **I can prove nothing was lost before anything goes live**.
  > AC: Given the legacy Django 2.0 SQL dump, When the import pipeline runs in dry-run mode, Then it remaps books as unique editions, authors (M2M), categories, dimensions, and stock states into the Story-1.2 schema without writing production tables, and the run is one-shot and re-runnable (FR-14)
  > AC: Given the dry-run report, When a row cannot be remapped, Then it appears in the report with a reason — nothing is silently dropped; an empty skip-list is an explicit, visible result
  > AC: Given the import's reconciliation step, When it completes, Then record counts reconcile 100% for active books, authors, and categories between the legacy dump and the new database (SC-6's evidence), and a field-level spot check passes on 50 sampled books (title, author relations, category, stock state, price)
  > AC: Given mixed Arabic/French legacy titles and free-text attribution, When remapped, Then titles survive intact (no mid-word truncation) and attribution kinds are normalized into the `published-by` / `distributed-for` / `co-published` model from Story 1.4
  > Spec: specs/planning-artifacts/epics.md#story-3-1
- [x] Story 3.2: Legacy Media Migration
  > As a **the owner**
  > I want **every legacy cover and summary to migrate as a watermarked, hash-versioned asset — through the same pipeline staff uploads use**
  > So that **the moat is protected from the first migrated byte and no asset silently disappears**.
  > AC: Given the imported book records, When media migration runs, Then front cover, back cover, and summary PDF per book flow through the Epic-1 ingest pipeline (validate → Pillow → pikepdf watermark → Ghostscript downsample → hash-versioned store) — the same path as Scanner Bridge uploads, no parallel route (FR-15, DR-1)
  > AC: Given a book whose source media is missing, When the migration reaches it, Then the asset is reported in the dry-run report — never silently dropped — and the book page renders with a fixed-aspect placeholder cover (no layout hole)
  > AC: Given the migrated library, When the NFR-8 checks run, Then 100% of migrated summary scans carry the watermark (per-ingest check + the Story-1.3 audit job over the full set once), and served summaries meet the ≤ 5 MB median
  > AC: Given the reconciliation, When it completes, Then every migrated book has all source-present assets as jacket pairs + summaries, and the media count reconciles against the legacy media table (SC-5/SC-6 evidence)
  > Spec: specs/planning-artifacts/epics.md#story-3-2
- [x] Story 3.3: 301 Redirect Map & Canonical Validation
  > As a **a returning visitor from a years-old Google link**
  > I want **every legacy book URL to land me on the right new page in a single hop**
  > So that **the link still works and the rankings it carries survive**.
  > AC: Given the imported catalog and the legacy URL list, When `redirects_map.py` generates the map, Then every legacy book URL maps to exactly one canonical new URL (`/books/{slug}`) — single hop by construction
  > AC: Given the redirect engine, When a legacy URL is requested, Then it returns a single-hop 301 to the new URL; the map is served by the app/Caddy configuration checked into `deploy/`
  > AC: Given the full legacy URL list, When the validation crawl runs, Then 0 × 404, 0 × 410, and 0 redirect chains — every legacy URL resolves in one hop (FR-16's acceptance)
  > AC: Given the new pages, When canonicals are inspected, Then each book and author page carries exactly one canonical URL, with the sitemap and structured data agreeing with it (composing Story 1.5/1.8 surfaces)
  > Spec: specs/planning-artifacts/epics.md#story-3-3
- [x] Story 3.4: Cutover Runbook — Scripted & Rehearsed
  > As a **the owner (the night of the flip)**
  > I want **the cutover as a checklisted, re-runnable script — rehearsed against a copy of the dump before the real flip**
  > So that **launch night is a procedure, not an adventure**.
  > AC: Given `deploy/scripts/cutover.sh` and its checklist, When read, Then the runbook covers the architecture's sequence: Search Console baseline capture (pre-flip, on the legacy site) → admin freeze → final legacy import → 301 map activation → DNS flip → post-cutover crawl validation — each step checklisted and individually re-runnable
  > AC: Given a copy of the legacy dump in the dev environment, When the rehearsal runs, Then final import + 301 activation + post-cutover crawl all execute cleanly end-to-end (the flip itself is Epic 4's live story; its machinery is proven here)
  > AC: Given a failed step mid-runbook, When it occurs, Then the runbook halts at the failed checklist item with its state visible — never continues silently, and the admin freeze releases cleanly
  > AC: Given the rehearsal output, When R1 sign-off reviews it, Then the reconciliation counts (3.1), media report (3.2), and 301 crawl (3.3) are attached as launch evidence for the Epic 4 gate
  > Spec: specs/planning-artifacts/epics.md#story-3-4
### The Zero-Nephew Launch — Production Platform & Owner-Run Operations
> Goal: The shop goes live on a single droplet the owner controls without a developer: one-command deploy and restore, daily backups with a weekly automated restore test and admin-visible status, self-hosted dashboards plus a free external uptime probe, blocking performance gates proven under load — and the cutover executed per the rehearsed runbook with Google rankings preserved. No new FRs: this epic executes FR-14..16's live cutover and owns the operational NFRs (SC-4/NFR-13's home).

- [x] Story 4.1: Production Deployment Platform
  > As a **the owner**
  > I want **a fresh VPS turned into the serving site by one documented command — and redeployment to stay one command forever**
  > So that **the shop's server is mine to run, not a developer's to visit**.
  > AC: Given a fresh 1 GB DigitalOcean droplet on a Debian 13 host (owner decision C, provisioned by the playbook from the DO API token), When the Ansible playbook runs (`provision → harden → docker → stack → seed-restore`), Then SSH is hardened, the firewall is up, and the full Compose stack serves the site: app + Caddy 2.11 + builder + VictoriaMetrics + VictoriaLogs + Grafana + ntfy, with SQLite, media, and telemetry as volumes
  > AC: Given the DO API token the playbook consumes (guardrails, owner request 2026-11-23), When the playbook runs, Then it acts create-only: the token contract is `droplet:create` + `droplet:read` + `ssh_key:read` + `firewall:read` (read-only, required by the community.digitalocean droplet module) — no delete/update scopes exist, so no existing droplet (including the legacy 9-year one) can ever be removed by automation; a droplet named `dalfk-ng` already existing aborts the run with a clear message instead of touching it; the created droplet is tagged `dalfk-ng` and only tagged resources are referenced; the token is revoked by the owner after cutover
  > AC: Given the ntfy service in the Compose stack, When provisioned by the Ansible role, Then its auth configuration (user/token database backing the orders-topic ACL) is provisioned, and Caddy exposes the ntfy endpoints only as required for authenticated device subscribe/publish — Story 5.3's protected topic has its enforcement home here (DR-3's perimeter holds on the notification plane)
  > AC: Given the droplet's 1 GB memory envelope (owner decision C, 2026-11-23 — budget-first sizing on a Debian 13 host, with Story 4.5 as the measuring instrument and a pre-authorized 2 GB bump at the flip gate), When the Compose stack is inspected, Then per-service `mem_limit`s are set (the app's limit sized above the ingest spike), a ≥ 4 GB swap file is provisioned by the Ansible role and is load-bearing at this envelope, and the builder runs under a tightened Node heap cap (`--max-old-space-size`); the builder defers while ingest jobs are processing, and the documented fallback is the pre-authorized vertical bump to 2 GB at the Story-4.6 flip gate if measurement demands
  > AC: Given Caddy in front, When the site is served, Then Caddy's `file_server` is the server of record for web-static and media — the NFR-4 concurrency decision, consistent with Story 1.5 — with TLS issued and auto-renewed (NFR-9 by configuration), security headers + CSP set once at the proxy for all responses (CI-asserted since Story 1.1), media long-cache versioned URLs, HTML short-TTL/ETag, and `/api` + `/admin` carrying `X-Robots-Tag: noindex`; FastAPI serves the API and the admin SPA only
  > AC: Given a merge to `main` passing all gates, When CI completes, Then the multi-stage image is pushed to GHCR and Ansible deploys it with `alembic upgrade head`, the builder runs the first full prerender on-droplet against the live DB, and `deploy.sh` remains the documented manual wrapper for the same flow
  > AC: Given the Ansible fresh-VPS + seed-restore path, When exercised, Then it doubles as staging validation and the disaster-recovery rehearsal (the architecture's zero-cost, one-production-environment posture)
  > AC: Given the shop's secret material, When the deployment is inspected, Then secrets live only in the droplet's `.env` / rclone config — never in the repo
  > Spec: specs/planning-artifacts/epics.md#story-4-1
- [x] Story 4.2: Self-Hosted Observability Plane
  > As a **the owner**
  > I want **the shop's health visible on my own dashboards — with alerts that reach my pocket through the same channel orders will use**
  > So that **I know about problems before customers do, with zero SaaS bills**.
  > AC: Given the FastAPI app, When it runs, Then OpenTelemetry instrumentation exports OTLP to VictoriaMetrics (metrics) + VictoriaLogs (logs) on the same VPS, and every request log carries a correlation ID, route, latency, and error stack when applicable
  > AC: Given Grafana OSS, When provisioned from `deploy/grafana/`, Then system-health dashboards exist for request rate, error rate, latency p95, and ingest-job health, with alert rules (error-rate, latency, backup failures) notifying through ntfy + email — one notification subsystem, several uses
  > AC: Given an error above warning severity, When it occurs, Then it is never silent: it appears in VictoriaLogs with severity filtering and, per rules, in an alert
  > AC: Given the admin's Arabic-RTL stats surface, When opened, Then it reads the shop's own `analytics_events` / `change_log` tables (server-side, no third-party trackers) and is ready to surface product usage as those events begin in later epics — DR-3's privacy regime honored
  > Spec: specs/planning-artifacts/epics.md#story-4-2
- [x] Story 4.3: Backups, One-Command Restore & Weekly Verification
  > As a **the owner**
  > I want **the whole business backed up daily, off-site, and proven restorable — with the status visible on my admin**
  > So that **one server is a choice, not a gamble**.
  > AC: Given the live SQLite database, When the daily backup runs (host cron), Then it uses SQLite's online-backup mechanism — never a raw copy of a live WAL file — alongside the media library, rotated locally per the documented window
  > AC: Given the local backups, When the rclone sync runs, Then copies land in the shop's own OneDrive on their own documented retention window, aligned with DR-3's deletion-propagation duty (backups are never queried directly as customer records)
  > AC: Given the weekly automated restore test, When it runs, Then a restore from the latest local backup is exercised automatically: record counts reconcile and 5 random summary PDFs open readable — the result is recorded (NFR-7's verification)
  > AC: Given the admin, When the owner opens the backup status screen, Then last-backup time, next scheduled run, last restore-test result, and any failures are visible in Arabic without developer vocabulary
  > AC: Given a disaster, When `restore.sh` runs per the bilingual runbook, Then the database and media restore in one documented owner-runnable command (SC-4/NFR-13)
  > Spec: specs/planning-artifacts/epics.md#story-4-3
- [ ] Story 4.4: Uptime Probe — External + On-Box
  > As a **the owner**
  > I want **an uptime watch that lives outside the server it watches**
  > So that **a dead droplet can't tell me everything is fine**.
  > AC: Given the free external prober (UptimeRobot-class), When configured on the public URL at a 5-minute interval, Then outages alert through email + ntfy, and the probe's own status page/URL is documented in the runbook
  > AC: Given the on-box Grafana health checks, When an app-level fault occurs (error-rate spike, latency, backup failure), Then they alert through ntfy as defense in depth — the external plane catches droplet/network outages, the on-box plane catches application faults (NFR-6's two planes)
  > AC: Given a month in production, When uptime is measured, Then the external monitor's monthly report evidences NFR-6's ≥ 99.5% target
  > AC: Given the standing production-check cadences the NFRs name (NFR-1 weekly production Lighthouse, NFR-9 post-renewal TLS scan, the pdf.js pin-review tickler), When the host-level cron runs beside the backup scripts, Then the weekly production Lighthouse capture reports on home/catalog/top book pages, a TLS-grade scan fires on Caddy's certificate-renewal event, and the pin-review tickler re-evaluates the pdf.js 2.16.x pin against the NFR-15 device floor — Story 4.6's launch checklist records all three as standing cadences, not one-time checks
  > Spec: specs/planning-artifacts/epics.md#story-4-4
- [ ] Story 4.5: Pre-Launch Load Tests
  > As a **a visitor on launch day (spike traffic)**
  > I want **the single-server shape proven at load before the flip**
  > So that **relaunch day doesn't become outage day**.
  > AC: Given the production-shaped stack (Compose, full migrated-scale catalog), When the load test drives 100 concurrent users at prerendered pages, Then p95 server response ≤ 200 ms (NFR-4) — cache-first serving holds under the spike, results documented
  > AC: Given the same load against `/api/search` on the full catalog, When measured, Then p95 ≤ 1 s (NFR-5) — composing Story 1.9's measurement into launch evidence
  > AC: Given a media-processing spike during load, When ingest jobs run concurrently with traffic, Then page serving stays within budget (CPU-bound media work stays off the request path per the architecture)
  > AC: Given the dangerous coincidence — a full Node rebuild triggered during a large-summary ingest, When both run concurrently on the 1 GB droplet (owner decision C, 2026-11-23; swap made load-bearing), Then no OOM kills occur and page serving stays within budget — Story 4.1's memory controls (per-service mem_limits, the swap file, the builder heap cap, the builder-defers-while-ingesting rule) hold under exactly this scenario; if it cannot hold at 1 GB, the pre-authorized 2 GB bump at the flip gate fires
  > AC: Given the results, When recorded, Then they attach to the launch checklist (Story 4.6) as pass/fail gates, not informational notes
  > Spec: specs/planning-artifacts/epics.md#story-4-5
- [ ] Story 4.6: Launch — Execute the Cutover & Verify
  > As a **the owner (launch night) and every visitor arriving from an old Google link**
  > I want **the rehearsed cutover executed live and the aftermath verified**
  > So that **the shop wakes up on its new site with rankings, content, and dignity intact**.
  > AC: Given Epics 1–3 complete, the ops plane green (4.1–4.5), and the CSP-hydration verification green (Story 1.12 probe re-run + Story 1.13 compose-smoke through the production-shaped stack) — flip gate added 2026-11-23, sprint change proposal, When launch night arrives, Then the rehearsed runbook executes live in order: Search Console baseline captured on the legacy site → admin freeze → final legacy import → 301 map activation → DNS flip → post-cutover crawl
  > AC: Given the two unused GoDaddy CNAMEs (`gestion`, `logs` — legacy-box services the owner confirmed unused on 2026-11-23), When the DNS flip edits the apex A record, Then no runbook step depends on them; they resolve to the new droplet and break harmlessly (nothing consumes them), and deleting the two records is the owner's optional post-launch tidy-up
  > AC: Given the post-cutover crawl, When it completes, Then every legacy book URL returns a single-hop 301 with 0 × 404/410 (FR-16's live completion; SC-6 sign-off with the reconciliation counts attached)
  > AC: Given the new site at launch, When verification runs, Then the no-JS crawl of the 100 most-visited URLs passes, production Lighthouse ≥ 90 holds on home/catalog/top book pages, the external TLS scan grades A, and the standing cadences from Story 4.4 (weekly production Lighthouse, post-renewal TLS scan, pdf.js pin-review) are recorded on the launch checklist
  > AC: Given the first month after relaunch, When staff publish real editions, Then NFR-12's timing is re-verified on 3 real editions (SC-3's month-1 clause), and the owner's help-request count for routine ops reads zero (SC-4)
  > AC: Given Search Console, When monitored monthly against the captured baseline, Then impressions/clicks are tracked toward parity within 3 months (SC-2's measurement begins here — evidence for the R1→R2 decision gate)
  > AC: Given Search Console image-query data for the 4–6 weeks after cutover, When the owner reviews legacy `/media/*` traffic, Then the accept-the-loss decision (owner, 2026-11-23) is revisited only if the image-query collapse is material — legacy media remains in `legacy_backup/` so a media URL map can still be built later without re-import
  > Spec: specs/planning-artifacts/epics.md#story-4-6
### Orders Without Ceremony — Release 2
> Goal: Gated by the R1 decision gate (catalog relaunched, rankings intact, team confident) and the owner's completed CNDP prior declaration: a customer gathers books into an account-free cart that survives reloads and computes totals from fixed prices, then checks out in one screen or sends the order as a prefilled WhatsApp message; every order — web automatic, WhatsApp and phone staff-entered in ≤ 30 seconds — lands in one Order Ledger that sounds on the tablet, pushes through self-hosted ntfy, and emails within 60 seconds; the shop closes each order with three taps of truth, recognizes returning customers by phone number, prints packing slips carrying the computed total, and serves Gulf buyers the welcome mat. Customer data stays minimal — deletable in one action, anonymized after 24 months, with deletion propagating to backups.

- [ ] Story 5.1: Order Ledger Core & the 30-Second Quick-Add Row
  > As a **staff member (a phone order just ended)**
  > I want **to log the order in one row without leaving the Ledger**
  > So that **every order that arrives on any channel exists in one list — in under 30 seconds**.
  > AC: Given the Alembic migration for this story, When it runs, Then `orders` exists storing only name, phone, city, note, line items, source (web/whatsapp/phone), state, timestamps, and the server-computed total in integer centimes — no payment data field exists anywhere (NFR-17's inventory)
  > AC: Given the Order Ledger page, When a staff member opens it, Then the OrderQuickAddRow is the first focusable element: title field with search-as-you-type over existing books (free text accepted — the book can be attached later without losing the order), quantity, price, phone, city, note, and a large «أضف» button — every field visibly labeled in Arabic, never placeholder-only
  > AC: Given the quick-add row, When a WhatsApp/phone order is entered, Then the order is created with the correct source tag in ≤ 30 seconds of staff effort (FR-19's budget, timed in acceptance)
  > AC: Given a duplicate order for the same phone within a short window, When «أضف» is tapped, Then the row prompts «هل هذا الطلب موجود؟» before creating a second one
  > AC: Given the ledger list, When orders from all three sources exist, Then each shows source, timestamps, and customer phone; the empty state («لا توجد طلبات اليوم») renders with the quick-add row still ready
  > Spec: specs/planning-artifacts/epics.md#story-5-1
- [ ] Story 5.2: The Order Card — Three Taps of Truth
  > As a **staff member**
  > I want **to advance an order with one tap per state and have nothing depend on memory**
  > So that **the shop closes every order the same working day and no order hides**.
  > AC: Given an order in the Ledger, When its card renders, Then the state row shows the shop's own words in operational order — جديد / تم التواصل / تم التجهيز / تم — as a radiogroup of buttons with `aria-pressed`, ≥ 56px targets
  > AC: Given any state button, When tapped, Then the transition commits in one tap with a timestamp — no confirmation dialog; a mis-tap is corrected by tapping the next state (FR-20)
  > AC: Given cancellation, When chosen, Then it requires a reason, is recorded distinctly from done, and the change log notes it (stock state consequences flow per the record)
  > AC: Given an order uncontacted for more than 4 working hours, When the Ledger renders, Then the order flags itself visually and the flag is announced to screen readers — working hours read from config (Africa/Casablanca + shop hours), never hardcoded
  > AC: Given the Ledger, When it refreshes, Then the 30-second poll updates rows in place — never flashing a loading state over existing rows
  > Spec: specs/planning-artifacts/epics.md#story-5-2
- [ ] Story 5.3: The Parrot — Three Channels in 60 Seconds
  > As a **staff member (my hands are full)**
  > I want **every new order to announce itself three ways — sound, push, and email**
  > So that **no order waits unseen, even if I missed the sound**.
  > AC: Given an order created on any source (web automatic or staff quick-add), When it commits, Then the parrot fires server-side: a push to the self-hosted ntfy orders topic and an email through the Story-2.7 SMTP service via the jobs table with retry — independent of any open tab
  > AC: Given the ntfy orders topic, When its access control and payload are inspected, Then it is ACL-protected per DR-3: staff subscribe with per-device access tokens issued at enrollment, unauthenticated subscribe/publish attempts are rejected (403), and the push payload is minimized — order id plus a plain Arabic «طلب جديد»; customer details are read from the Ledger, never broadcast
  > AC: Given 10 consecutive test orders, When measured, Then all three channels deliver within 60 seconds of order creation against the ACL-protected topic (NFR-11's protocol, per release)
  > AC: Given the ntfy topic, When other alert rules fire (Grafana, uptime), Then they ride the same topic — one notification subsystem, several uses
  > Spec: specs/planning-artifacts/epics.md#story-5-3
- [ ] Story 5.4: The Cart Without an Account
  > As a **a visitor (Haj Larbi building a restock list)**
  > I want **a light cart tray that survives reloads and never asks me to sign up**
  > So that **I can gather the code and its commentary before checking out**.
  > AC: Given any BookCard or the book page's ThumbBar, When «اطلبه الآن» / add is tapped, Then the book joins the cart (Zustand persist → localStorage, versioned schema with migrations, capped ~100 line items) and the count badge updates via `aria-live` — no sign-up step exists anywhere in the flow
  > AC: Given the CartSheet, When opened from the header badge, Then it docks as a bottom drawer (~85% height): line items with cover thumb, quantity stepper, line total, remove («احذف [عنوان الكتاب]»), running total announced politely, «إتمام الطلب» primary + «متابعة التصفّح» secondary
  > AC: Given a page reload, When the visitor returns, Then the cart and its count survive (FR-17); the store hydrates after first paint — the prerendered page is complete without it (NFR-16 preserved)
  > AC: Given a 2016-era Android reference device, When the cart is used, Then add, adjust, and remove all work smoothly, and every change recomputes the total from fixed per-book prices
  > AC: Given an empty cart, When opened, Then «سلّتك فارغة» + «تصفّح الإصدارات» — never a disabled checkout button
  > AC: Given desktop, When the sheet opens, Then it docks as a side sheet (inline-end) per the UX breakpoints, with the dialog pattern intact
  > Spec: specs/planning-artifacts/epics.md#story-5-4
- [ ] Story 5.5: One-Screen Checkout — Web Form or Prefilled WhatsApp
  > As a **a customer ready to order**
  > I want **one screen — name, phone, city, note — or a prefilled WhatsApp message**
  > So that **placing the order takes less effort than a phone call, with a human confirming after**.
  > AC: Given the checkout screen, When it renders, Then the cart summary and computed total sit above the four fields (React Aria fields per the UX form rules: visible labels, validate on blur, the phone's live format hint «06X XX XX XX», fields never cleared on error, submit never disabled, busy state «جارٍ الإرسال…»)
  > AC: Given the honeypot field and rate limits, When a bot submits, Then it is silently discarded / throttled (10 orders/min/IP) — no CAPTCHA anywhere
  > AC: Given a submitted web order, When `POST /api/orders` receives it, Then the server re-validates every book ID and computes the total from fixed prices — the client's displayed total is guidance, never trusted; the ledger entry is created automatically with `source=web` carrying the computed total (FR-18)
  > AC: Given an invalid phone (non-Moroccan, non-GCC format), When validation runs, Then it fails with a specific Arabic message beneath the field — a wrong number means a lost order, so this is the one field watched live
  > AC: Given a successful submission, When the confirmation renders, Then it states the DR-4 promise explicitly and atomically — «طلبك أُرسل. سنتصل بك اليوم على الرقم …» — never implying payment or instant fulfillment, and it is announced `aria-atomic` as one complete promise
  > AC: Given the WhatsApp option, When chosen, Then `wa.me` opens with a prefilled message carrying the cart and its computed total — the order lands via the staff-entered path (source=WhatsApp)
  > AC: Given the R2 launch checklist, When checkout ships to production, Then the CNDP prior declaration is confirmed complete on the checklist before the flip — the point personal-data collection begins (DR-3's formality as a hard gate, not an assumption)
  > Spec: specs/planning-artifacts/epics.md#story-5-5
- [ ] Story 5.6: Tap-to-Act & the Returning Customer
  > As a **staff member calling the customer back**
  > I want **their number one tap away and their history one glance away**
  > So that **the human close is fast and personal — without any account machinery**.
  > AC: Given an Order Card, When the customer's number is tapped, Then it initiates a call (`tel:`) or opens WhatsApp (`wa.me`) with the number preloaded — both intents verified on the shop's Android tablet (FR-22)
  > AC: Given an order from a previously seen phone number, When its card renders, Then that customer's prior orders display (FR-23) — recognition by number alone, with no account-creation prompt anywhere in the product
  > AC: Given the phone link, When inspected, Then it is a real link that dials on any device, announced accessibly as the action it performs
  > Spec: specs/planning-artifacts/epics.md#story-5-6
- [ ] Story 5.7: The Packing Slip
  > As a **the order preparer**
  > I want **a printed slip per order carrying what I need at the shelf**
  > So that **preparation doesn't depend on the tablet being free**.
  > AC: Given an order in any state, When «طباعة وصل الإرسال» is tapped, Then the print stylesheet renders the slip: line items with quantities, the customer's city and note, the computed total as preparer guidance, and the shop's contact details — page chrome dropped
  > AC: Given a mixed-quantity order (multiple titles, varying quantities), When printed on the shop's printer, Then the slip is correct and legible — verified on the shop's actual printer (FR-24)
  > Spec: specs/planning-artifacts/epics.md#story-5-7
- [ ] Story 5.8: The Gulf Welcome Mat
  > As a **a Gulf buyer (GCC states)**
  > I want **the site to finally tell me how to order from abroad**
  > So that **I can start the conversation I'm already used to having by phone**.
  > AC: Given the Gulf page (`pages` route), When visited, Then it explains ordering from the GCC: WhatsApp/email contact, per-order shipping quote, bank transfer — with the DR-4 request framing and its OG card rendering cleanly in chat
  > AC: Given a contact tap on the page (WhatsApp or email), When it occurs, Then a `contact_tap` event lands in `analytics_events` and the count is visible in the admin stats surface (FR-25; SC-12's measurement begins — non-zero within 3 months of shipping is the PRD's target)
  > AC: Given the page, When loaded on weak 3G, Then it holds the same performance and a11y gates as every public route
  > Spec: specs/planning-artifacts/epics.md#story-5-8
- [ ] Story 5.9: Customer Data Lifecycle — Minimal, Deletable, Anonymized
  > As a **the owner (a customer asked to be forgotten / the law requires the schedule)**
  > I want **customer data kept to the minimum, deletable in one action, and reduced to anonymous statistics on schedule**
  > So that **the shop honors Law 09-08 without ceremony — and the sales history survives the identity**.
  > AC: Given a customer's deletion request, When a staff member performs the one-action deletion from the Order Card, Then the personal identifiers (name, phone, city, note) are removed from the live database immediately — verified by database inspection (NFR-17's test)
  > AC: Given the rotating backups (local + OneDrive), When copies age past their documented retention windows, Then the deletion propagates as each ages out — backups are never queried directly as customer records (DR-3)
  > AC: Given completed orders older than 24 months, When the APScheduler anonymization job runs, Then their personal identifiers are automatically reduced to anonymized order statistics — the record survives as sales history, the identity does not
  > AC: Given an access or rectification request, When a staff member handles it, Then the same one-action staff path serves it — copy or correction, no developer involved
  > AC: Given the runbook, When read, Then the retention schedule, deletion procedure, and backup-propagation behavior are documented in plain language (bilingual, Arabic-first)
  > Spec: specs/planning-artifacts/epics.md#story-5-9
- [ ] Story 5.10: R2 Release Gates — Accessibility & Device Hardening
  > As a **visitor on a cracked 2016-era Android — including screen-reader users at the moment of checkout — and the staff working the Ledger**
  > I want **checkout and the Ledger held to the same blocking accessibility and device gates as the R1 catalog**
  > So that **dignity holds at the moment of commitment, on every device, whatever the assistive technology**.
  > AC: Given the R2 public routes (checkout, the Gulf welcome mat), When the axe-core Playwright suite runs, Then zero critical violations — the automated gate extends to every new route (NFR-14)
  > AC: Given the manual Arabic screen-reader pass (NFR-14's five-page letter — checkout and the Ledger are two of the five), When VoiceOver (iOS Safari) and TalkBack (Android Chrome) traverse checkout and the Ledger, Then interactive elements announce outcome-named Arabic labels, the running total and the order confirmation are announced politely and atomically, the state row reads as a correct radiogroup, and the stale-order flag is announced, not just colored
  > AC: Given the manual keyboard pass, When checkout and the Ledger are traversed without a pointer, Then tab order follows the RTL reading order, focus is visible and restored after the CartSheet closes, and a failed submit scrolls to and focuses the first error (UX-DR11/DR16)
  > AC: Given the three reference devices on a throttled-3G profile, When the checkout flow and the Ledger are exercised end-to-end, Then the full journey works on the 2016-era Android, the modern Android, and the recent iPhone — evidence recorded for R2 sign-off (NFR-15)
  > AC: Given reflow and forced-colors checks, When run at 320px width, 200% zoom, and Windows High Contrast, Then the checkout form and the Ledger hold without horizontal scroll and lose no meaning — labels and icons carry every state independently (UX-DR19)
  > AC: Given the R2 launch checklist, When compiled, Then this story's evidence attaches beside the CNDP prior declaration and the 10-order parrot measurement — R2 does not ship without it
  > Spec: specs/planning-artifacts/epics.md#story-5-10
### Demand Creation & the Moat — Release 3
> Goal: Gated by R2 metrics proving the team trusts the order pipeline: returning visitors see "new since your last visit" — the full change log since their last visit, not the shelf's 30-day window — without an account; every published book generates its social post in one tap; stand QR posters and Meta ad campaigns land on tracked URLs reported per event and per campaign; after the 50-book pilot meets its exit criterion, search-inside answers page-level queries over the summary corpus and opens the watermarked PDF without raw text ever reaching the browser; and prospective authors take the Publish-With-Us path into a WhatsApp inquiry.

- [ ] Story 6.1: Restock Radar — "New Since Your Last Visit"
  > As a **a returning bookshop owner (Haj Larbi, two weeks later)**
  > I want **to see exactly what changed since my last visit — without an account**
  > So that **the shop remembers me kindly, and a long absence means a fuller list, not an empty one**.
  > AC: Given an anonymous visitor with a stored last-visit timestamp (no PII), When they return, Then the Restock Radar surfaces only post-last-visit changes — new editions and restocks from the full change log, not the FR-32 shelf's 30-day window (FR-26)
  > AC: Given a visitor absent for months, When they return, Then everything missed in the whole window appears — a long absence surfaces the full backlog, never "nothing new"
  > AC: Given a first-time visitor, When they arrive, Then no personalization renders — the radar only ever speaks to a known last visit (anonymous, account-free)
  > AC: Given a return visit with no changes since, When the radar renders, Then an honest empty state appears with the browse CTA — never a blank area
  > Spec: specs/planning-artifacts/epics.md#story-6-1
- [ ] Story 6.2: The Social Flywheel — One-Tap Post
  > As a **staff member (the book just went live)**
  > I want **the social post generated in one tap from the published book**
  > So that **marketing never waits for the catalog and the catalog never goes stale**.
  > AC: Given a published book, When «أنشئ منشورًا» is tapped in the admin, Then the post renders per-channel — Facebook/Instagram format with the cover image, Arabic copy, and the book's link — ready for manual publishing (the free posture: rendered output, no API integration)
  > AC: Given the flywheel, When used on each new book, Then ≥ 1 post per new book with ≤ 1 minute of staff effort and zero developer steps (FR-27; SC-11's per-book cadence)
  > AC: Given the post generation, When it completes, Then the event is logged (change_log/analytics_events) so posting cadence is measurable
  > Spec: specs/planning-artifacts/epics.md#story-6-2
- [ ] Story 6.3: Stand QR Posters with Per-Event Tracking
  > As a **staff member prepping a book-fair stand**
  > I want **printable QR posters that land scanners on the book and count per event**
  > So that **physical presence becomes a measurable source of orders**.
  > AC: Given a book and an event label, When the QR poster is generated (server-side `qrcode`), Then a printable poster page renders with the QR landing on the book page via a tagged URL
  > AC: Given a scanned poster, When the tagged URL opens, Then the visitor lands on the correct book page and a `qr_scan` event with the event label lands in `analytics_events` — parsed server-side from URL parameters, no third-party tracker
  > AC: Given the admin stats surface, When multiple events exist, Then per-event scan counts report separately (FR-28; J-10's counted arrivals)
  > Spec: specs/planning-artifacts/epics.md#story-6-3
- [ ] Story 6.4: Campaign-Tagged Shelf URLs
  > As a **the owner running a Meta ad**
  > I want **campaign landings on the what's-new shelf, counted per campaign**
  > So that **ad spend is measurable without third-party trackers**.
  > AC: Given a distinct campaign URL (tagged what's-new shelf link), When a visitor lands from the ad, Then a `campaign_landing` event with the campaign tag lands in `analytics_events`, parsed server-side from URL parameters
  > AC: Given the admin stats surface, When campaigns report, Then each campaign's landings appear separately (FR-31; SC-11's per-campaign reporting)
  > AC: Given the campaign landing page, When loaded, Then it is the ordinary prerendered shelf — the same performance, a11y, and no-JS guarantees, with the tag as the only difference
  > Spec: specs/planning-artifacts/epics.md#story-6-4
- [ ] Story 6.5: Search-Inside the Corpus — Pilot & Launch
  > As a **a practitioner (J-8, daily reference use)**
  > I want **page-level search over the summary corpus that opens the watermarked PDF at the right page**
  > So that **the moat becomes a daily tool — without ever handing anyone the raw text**.
  > AC: Given the 50-book pilot corpus, When OCR runs, Then it builds a page-anchored internal FTS index — raw OCR text is stored server-side only and is never serialized to clients (verified by network inspection of search responses: no raw text in any payload)
  > AC: Given the fixed 20-query Arabic test set over the pilot corpus, When the pilot's exit criterion is measured, Then the expected page hit appears in top-3 results for ≥ 80% of queries — the launch gate; below the bar, the feature stays internal and the index improves instead
  > AC: Given a passing pilot and launch, When a visitor searches inside, Then page-level hits render and opening one launches the SummaryReader at the right page (page-anchored deep links composing Story 1.7)
  > AC: Given any search-inside interaction, When audited, Then the watermarked PDF remains the only public artifact (DR-1) — raw text, unwatermarked content, and downloadable corpora do not exist anywhere
  > AC: Given search-inside usage, When measured, Then events land in `analytics_events` and the admin stats surface reports usage growth (SC-11)
  > Spec: specs/planning-artifacts/epics.md#story-6-5
- [ ] Story 6.6: The Publish-With-Us Path
  > As a **a prospective author (a law professor with a manuscript)**
  > I want **a dignified path into a publishing conversation**
  > So that **the shop's second revenue line has a front door**.
  > AC: Given the Publish-With-Us page, When visited, Then the publishing-services offer renders with a WhatsApp inquiry flow — the inquiry opens WhatsApp with a prefilled message (free tap-to-chat posture)
  > AC: Given the page, When its links are inspected, Then the flow links back to the author-page catalog of published works (the PRD's FR-30 clause — proof by example)
  > AC: Given a contact tap, When it occurs, Then a `contact_tap` event lands in `analytics_events` and the count is visible in the admin stats surface (SC-12: non-zero within 3 months of shipping is the PRD's target)
  > AC: Given the page, When loaded on weak 3G, Then it holds the same performance, a11y, and prerender guarantees as every public route
  > Spec: specs/planning-artifacts/epics.md#story-6-6

## Completed

## Notes
- Follow TDD methodology (red-green-refactor)
- One story per Ralph loop iteration
- Update this file after completing each story
