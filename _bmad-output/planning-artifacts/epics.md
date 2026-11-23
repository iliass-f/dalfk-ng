---
stepsCompleted: [step-01-validate-prerequisites, step-02-design-epics, step-03-create-stories, step-04-final-validation]
inputDocuments:
  - _bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22.md
  - _bmad-output/planning-artifacts/architecture-dalfk-ng-2026-11-22.md
  - _bmad-output/planning-artifacts/ux-design-specification-dalfk-ng-2026-11-22.md
  - _bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22-validation-report-run3.md
workflowType: 'epics-stories'
project_name: 'dalfk-ng'
user_name: 'BMad'
date: '2026-11-22'
status: 'complete'
completedAt: '2026-11-22'
lastEdited: '2026-11-22'
editNote: 'IR disposition fold applied per implementation-readiness-report-dalfk-ng-2026-11-22.md — VA-1/2/3 Important rework (Story 5.10 added, Stories 5.3/4.1/4.5 reworked), VA-5/6/7/8 Minor folds (Stories 1.1/1.4/1.5/1.11/4.4/4.6), Caddy file_server as server of record, Naskh 700 + Sans 600 preload set'
---

# dalfk-ng - Epic Breakdown

## Overview

This document provides the complete epic and story breakdown for dalfk-ng, decomposing the requirements from the PRD, UX Design if it exists, and Architecture requirements into implementable stories.

**Input status note:** the PRD is the approved post-ARCH-fold text (5 editHistory entries — the 5th is the IR disposition fold) — FR-13 (named staff accounts, TOTP-only auth) and FR-21/NFR-11 (ntfy parrot channels) are the governing clauses; no superseded text is used. The architecture document's embedded §Architecture Validation Results is authoritative for validation findings (all resolved in place). Per the run-3 validation report, FR-13 covers three separable stories — sign-in, account management, recovery — and is split up front in story creation.

## Requirements Inventory

### Functional Requirements

**Release 1 — Public catalog (9)**

- FR-1: Browse the catalog — paginated catalog and category/author listing pages, filterable by stock state, each indexable; ≤ 24 books/page; full content with JS disabled.
- FR-2: Get the five-second answer on a book page — title, cover, author(s), edition number, print date, stock state, fixed retail price, publisher attribution ("Édité par Dar Al Afak" vs "Distribué pour [X]"), order path — all visible without scrolling at 360×640.
- FR-3: Follow edition relationships — supersedes/superseded-by as one-tap links; relation graph enforced acyclic at save.
- FR-4: Look inside — open the watermarked summary scan from the book page in ≤ 2 taps; served PDF carries the watermark; ingest optimizes size (median ≤ 5 MB).
- FR-5: Visit author pages — photo, bio, all works with their editions, shareable canonical link; WhatsApp unfurl verified on Android and iOS.
- FR-6: Search with legal structure — results grouped by type (the code, its commentaries, related doctrine); exact-match Arabic v1; p95 ≤ 1 s on the full migrated catalog; empty state echoes the query + 3 category links + browse CTA.
- FR-7: Share book and author links that unfurl cleanly in chat — OG tags on all templates; WhatsApp preview renders cover + Arabic title + author on Android and iOS.
- FR-8: Use the Edition Archive — superseded editions remain public, clearly marked non-current, with dated legal-historical framing; no superseded edition presented as current.
- FR-32: Browse the what's-new shelf — public, dated listing of latest editions and restocks on the home page; newest first; bounded to 30 days; current honest stock state per entry; one tap from catalog and category pages; prerendered and indexable.

**Release 1 — Admin (5)**

- FR-9: Create a new edition by cloning an existing book — authors, category, dimensions, relations carried over for editing; zero orphan fields; with FR-10/FR-11 meets SC-3 (< 5 minutes end-to-end).
- FR-10: Capture the jacket pair in the admin and ingest summary scans via the Scanner Bridge with automatic server-side cleanup and watermarking — 100% watermarked with zero manual steps; works on the office phone's camera; metadata stripped from stored files.
- FR-11: Work in Arabic-first RTL forms with autocomplete-first author/category/relation pickers — selecting an existing entity requires no create-entity dialog; Arabic inputs default to RTL.
- FR-12: Set stock states per edition (available / out of stock / out of print) — reflected on the public page on next load; out-of-print pages show the successor link when one exists.
- FR-13: Sign in to the admin as a named staff account — each person signs in as themselves (boss, Chafika, Mohcine, the uncle + manager-created helper accounts), identical working permissions for all except a single `can_manage_users` flag held by the boss and the uncle; either flagged manager can add/deactivate staff accounts; staff auth = account name + 6-digit Google Authenticator code (TOTP-only, no staff passwords; owner keeps password + optional TOTP); no roles/permissions UI beyond the one flag; every catalog, order, and account mutation records the acting account; per-account self-serve recovery (manager re-issues enrollment QR for lost phones with old secret invalidated; owner magic link + documented one-command SSH fallback). **Split directive (run-3 report): three separable stories — (a) sign-in, (b) account management, (c) recovery.**

**Release 1 — Migration (3)**

- FR-14: Migrate catalog data — books as unique editions, authors (M2M), categories, dimensions, stock states remapped from the legacy SQL dump; 100% record-count reconciliation; dry-run report lists every skipped row, nothing silently dropped.
- FR-15: Migrate media — front cover, back cover, summary PDF per book become the edition's watermarked jacket pair + summary asset; source-missing assets reported in the dry-run, never silently dropped.
- FR-16: Preserve rankings — every legacy book URL returns a single-hop 301 to its new URL; 0 × 404/410, 0 redirect chains; Search Console shows no coverage errors on legacy paths.

**Release 2 — Orders Without Ceremony (9)**

- FR-17: Use a cart without an account — add, remove, adjust quantities; survives page reload; works on a 2016-era Android; every change updates the total from fixed per-book prices; no sign-up step anywhere.
- FR-18: Check out in one screen — name + phone + city + note, or the same order as a prefilled WhatsApp message; Moroccan + GCC phone validation; web form auto-creates a ledger entry (source = web) carrying the computed total; WhatsApp option prefills the total (source = WhatsApp, staff-entered); DR-4 "we confirm by phone/WhatsApp" framing on all checkout surfaces.
- FR-19: Run one Order Ledger — web (automatic), WhatsApp (staff-entered), phone (staff-entered) orders in one list with source, timestamps, customer phone; staff enter a WhatsApp/phone order in ≤ 30 seconds via a single form.
- FR-20: Progress each order with three taps of truth — contacted → prepared → done/cancelled; each transition one tap + timestamp; cancelled distinct from done; uncontacted after 4 working hours visually flagged.
- FR-21: Hear every order — parrot notification on arrival: tablet sound + self-hosted ntfy push + email; all three channels delivered within 60 seconds over 10 consecutive test orders.
- FR-22: Act on an order in one tap — the customer's number in the Order Card initiates a call or WhatsApp conversation with the number preloaded (shop's Android tablet).
- FR-23: See a returning customer's order history when their phone number recurs; no account creation anywhere.
- FR-24: Print a packing slip per order — items, city, note, and the computed total as preparer guidance; prints correctly on the shop's printer for a mixed-quantity order.
- FR-25: Read the Gulf welcome mat — how to order from the GCC (WhatsApp/email, per-order shipping quote, bank transfer); page live with OG card; contact taps counted in analytics.

**Release 3 — Demand Creation & the Moat (6)**

- FR-26: Use Restock Radar — "new since your last visit" (new editions + restocks) for anonymous visitors; reads the full change log since last visit, not the FR-32 30-day window; a long absence surfaces everything missed.
- FR-27: Generate the social post in one tap from a published book — ≥ 1 post per new book; per-channel format (Facebook/Instagram image + Arabic copy + link); ≤ 1 minute staff effort; zero developer steps.
- FR-28: Print stand QR posters per book/event that land on the book page with scans tracked per event; per-event scan counts reported separately.
- FR-29: Search inside the corpus (Filigrane Fortress) — page-level hits over summary scans that open the watermarked PDF; raw text never exposed; launched after the 50-book pilot gate (expected page hit in top-3 for ≥ 80% of a fixed 20-query Arabic test set; network inspection shows no raw OCR text).
- FR-30: Take the Publish-With-Us path — publishing-services offer with WhatsApp inquiry flow; contact taps counted; inquiry flow links back to the author-page catalog of published works.
- FR-31: Land ad campaigns on the what's-new shelf with per-campaign tracking; distinct campaign URLs reported separately in analytics.

### NonFunctional Requirements

- NFR-1: Lighthouse ≥ 90 mobile on home, catalog, and the 10 most-visited book pages (Lighthouse CI at launch, weekly in production).
- NFR-2: Complete first view of any public page ≤ 1 MB compressed (HTML + CSS + JS + above-fold images) on the 10 most-visited book pages (network capture, cold cache).
- NFR-3: LCP ≤ 2.5 s on any public page template under simulated mobile throttling (Lighthouse CI).
- NFR-4: Prerendered pages p95 server response ≤ 200 ms under 100 concurrent users (pre-launch load test).
- NFR-5: Catalog search p95 ≤ 1 s under 100 concurrent users on the full migrated catalog (pre-launch load test).
- NFR-6: ≥ 99.5% monthly uptime (external monitor probing every 5 minutes).
- NFR-7: Daily automated backups of database and media library, verified by a weekly automated restore test (record counts reconciled, 5 random summary PDFs readable), with backup status visible in the admin; restore stays owner-runnable (one command).
- NFR-8: 100% of published scans watermarked at ingest — migration and ongoing — measured by ingest pipeline logs plus a monthly random 5% asset audit.
- NFR-9: All traffic over HTTPS with A-grade auto-renewed TLS (external TLS scan at launch and after each renewal).
- NFR-10: Only validated uploads accepted (JPEG/PNG/WebP images ≤ 15 MB; PDFs ≤ 50 MB), processed server-side with metadata stripped; malicious-upload attempts rejected or sanitized in acceptance tests.
- NFR-11: All three notification channels (tablet sound, self-hosted ntfy push, email) within 60 seconds of order creation (10 consecutive test orders per release).
- NFR-12: Trained staff complete a new-edition entry (clone → jacket pair → scan ingest → publish) in ≤ 5 minutes (timed trials: each staff member, 3 editions, before R1 sign-off).
- NFR-13: Zero developer intervention for routine operations (catalog entry/edit, stock changes, media ingest, social post, order processing, backup review) — owner's monthly help-request count target 0.
- NFR-14: WCAG 2.1 AA — zero critical automated-scan violations on all public routes per release, plus a manual keyboard and Arabic screen-reader pass on home, book, author, checkout, and ledger pages.
- NFR-15: Fully functional on Android 6+ Chrome, iOS 12+ Safari, and the latest two desktop Chrome/Firefox/Safari/Edge (manual pass on three reference devices before each release).
- NFR-16: Complete prerendered HTML for the 100 most-visited public URLs with JS disabled (scripted no-JS crawl at launch and monthly).
- NFR-17: Store only name, phone, city, note per order (no payment data; only stored credentials are the owner's password and per-account authenticator secrets); one-action staff deletion verified by database inspection; deletion propagates to rotating backups past the documented retention window (per DR-3).
- NFR-18: All UI strings rendered in Arabic with full RTL while preserving catalog metadata in its original language (Arabic/French); verified by a native-speaker review pass at R1 sign-off.

### Additional Requirements

**From the Architecture document (technical requirements that drive story structure — the architecture doc is the authority for details):**

- Starter template / repo initialization (ARCH: "the first implementation story"): composite scaffold via `pnpm create react-router@latest apps/web` (RRv7 framework mode, ssr:false + prerender) + `pnpm create vite@latest apps/admin -- --template react-ts` + Tailwind v4 into `packages/ui` + `uv init` FastAPI server (`fastapi[standard]`, `sqlalchemy>=2.1`, alembic, python-multipart, opentelemetry-instrumentation-fastapi; dev: pytest/httpx/ruff); pnpm workspace root (`apps/web`, `apps/admin`, `packages/ui`, `server/`, `deploy/`); Vite `build.target` pinned to RRv7's documented browser floor (Chrome 71 / Safari 12.1 / iOS 12.2) — a named configuration step, not the Vite default.
- Database foundation: SQLite WAL mode, `busy_timeout` 5s, `foreign_keys` ON; one-writer discipline (every write through the FastAPI process; the builder reads via the internal API, never the file); SQLAlchemy 2.1 ORM + Alembic as the only schema mutator; snake_case JSON/DB/API/TS everywhere (a camelCase field is a review-blocking bug); money as integer centimes; slugs as public URL identity with one canonical URL per book.
- Change log + analytics substrate (build early — everything downstream reads it): two append-only SQLite tables, `change_log` (past-tense events: `edition_published`, `stock_changed`, `order_contacted`, `user_created`… with `actor_id` + flat JSON payload — feeds FR-32's 30-day shelf and R3 Restock Radar full history) and `analytics_events` (`contact_tap`, `qr_scan`, `campaign_landing` — no PII ever); one log, two windowed read surfaces.
- Attribution invariant: every catalog mutation, order-state transition, ingest job, and account-management action records the acting account in `change_log.actor` — a mutation without a change-log row is a bug (wired from the first auth story onward, not retrofitted).
- Media ingest pipeline (build before any media exists — day-one watermark invariant): ONE pipeline shared by Scanner Bridge and migration — validate (magic-byte sniffing, Pillow/pikepdf parse verification, NFR-10 limits) → Pillow (resize to UX breakpoints, strip metadata, seal watermark, WebP + JPEG variants) → pikepdf (watermark stamp every page, linearize) → Ghostscript downsampling (≤ 5 MB median) → store hash-versioned → audit-log; in-process asyncio worker + ProcessPoolExecutor backed by a SQLite jobs table (status/retry/admin visibility «جارٍ المعالجة…», restart-safe); worker pool returns results, the runner alone writes job status (one-writer refinement from ARCH validation).
- NFR-8 monthly audit job (added by ARCH validation): `services/media/audit.py` — monthly random 5% asset audit as a scheduled job, results visible in the admin.
- Prerendering & caching: event-triggered full rebuild on-droplet — a Node builder container in Compose reruns `react-router build` on catalog events (publish/unpublish/stock change/ingest complete), debounced; output to the static volume Caddy's `file_server` serves (the decided server of record — FastAPI stays API + admin only); stale-until-regenerated ~1–3 min (FR-12's post-fold PRD letter now states this window explicitly; targeted regeneration is the recorded pull-forward trigger); RRv7 loaders fetch the FastAPI internal API (one implementation of each query, no TS/SQL duplication); immutable `Cache-Control` on hashed assets, short-TTL/ETag HTML, versioned long-cache media URLs (hash as cache-buster, never a query string).
- Auth & accounts: named staff accounts (owner-corrected; supersedes any shared-login model); staff auth TOTP-only via pyotp (no staff passwords), `qrcode` enrollment QR at account creation; owner password via Argon2id (argon2-cffi) + optional TOTP; server-side-signed cookie sessions (HttpOnly, Secure, SameSite=Strict, ~12 h sliding); per-account failed-attempt backoff (10 failures → 5-min lock) + login rate limit 5/min/IP; NO JWT, NO RBAC, no roles/permissions UI beyond the one `can_manage_users` flag.
- Self-serve recovery: owner = emailed magic link (parrot SMTP reused) + documented one-command SSH script fallback; staff lockout/lost phone = a manager re-issues the TOTP QR through user management (old secret invalidated); every recovery path owner-runnable (SC-4).
- Parrot notifications (R2, free posture): tablet sound (Web Audio, tap-to-arm per autoplay policy) + self-hosted ntfy (single Go binary in the Compose stack; staff subscribe to the ACL-protected orders topic with per-device access tokens; push payloads minimized per DR-3 — order id + Arabic notice, customer details read from the Ledger) + email (shop's existing mailbox over SMTP through the jobs table with retry); same topic carries Grafana alert rules — one notification subsystem, several uses; ledger freshness = 30-second polling on the Ledger page; the Ledger — not the sound — is the source of truth.
- Order submission security: `POST /api/orders` re-validates every book ID and computes the total from fixed prices server-side (client total is guidance, never trusted); checkout honeypot + slowapi rate limits (login 5/min/IP · orders 10/min/IP · search 60/min/IP); Moroccan + GCC phone validation; NO CAPTCHA anywhere.
- Sanitizer: nh3 allow-list (`p ul ol li strong em br a[href]`), stripped script/style/handlers/iframe/object/inline-style, scoped to `.book-description`; plain-text OG excerpt derived server-side; XSS-fixture unit tests mandated (`test_description_sanitizer_xss_fixtures`).
- Search: SQLite FTS5 + unicode61 tokenizer + Arabic normalization (strip tashkeel, fold alef forms) at index and query time; runtime `/api/search` grouped by legal-structure facet.
- Scheduled jobs: APScheduler in-process (24-month anonymization per DR-3, weekly `PRAGMA quick_check`); host-level cron for backup + rclone→OneDrive scripts; retention/deletion pipeline: 24-month anonymization job, one-action staff deletion, propagation to rotating backups.
- R2 launch gate (DR-3, added to the launch runbook by ARCH validation): the owner completes the CNDP prior declaration before Release 2 checkout launches — the point personal-data collection begins; carried in the R2 launch-checklist story, not silently assumed.
- Observability (self-hosted, owner decision): OTel instrumentation (`opentelemetry-instrumentation-fastAPI`) exporting OTLP to VictoriaMetrics single (metrics) + VictoriaLogs (logs) + Grafana OSS (dashboards + alerting) — all single-binary services in the same Compose file; no trace backend at R1; structured logs with request-id/route/latency/correlation IDs; Grafana alert rules (error rate, latency p95, backup health, ingest errors) notify through ntfy + email; product usage analytics = server-side `analytics_events` surfaced in a small Arabic-RTL stats surface in the admin — no third-party client trackers (DR-3, ≤ 1 MB budget, no-JS crawl).
- Uptime: free external prober (UptimeRobot-class, 5-min interval, alerts → email + ntfy) on the public URL PLUS on-box Grafana health checks (defense in depth; the probe must live outside the box it watches).
- Backups: daily SQLite online-backup (never a raw copy of a live WAL file) + media library, rotated locally; periodic off-site sync to the shop's OneDrive via rclone on its own documented retention window (DR-3 deletion propagation holds off-site); weekly automated restore test against the local copy; backup status visible in the admin; `restore.sh` = documented one-command owner operation.
- Deployment: 2 GB DigitalOcean droplet; Docker Compose services: app + Caddy 2.11 (automatic TLS: NFR-9 by configuration; security headers + CSP + media long-cache + `/api` `/admin` noindex) + builder + VictoriaMetrics + VictoriaLogs + Grafana + ntfy; SQLite, media, telemetry as volumes; Ansible playbook = droplet creation, SSH hardening + firewall, Docker install, stack deploy, seed-restore from latest backup (doubles as DR runbook and staging validation); `deploy.sh` / `restore.sh` thin bilingual owner wrappers.
- CI/CD: GitHub Actions + GHCR — lint (ruff + oxlint/eslint) → typecheck (tsc + pyright) → tests (pytest + httpx on SQLite fixtures; Vitest + Testing Library) → multi-stage Docker build (Node stage builds both frontends, static output baked into slim uv image) → **blocking** gates: Lighthouse CI ≥ 90 + LCP ≤ 2.5 s + ≤ 1 MB first-view capture on the 10 most-visited book pages → Ansible deploy on merge to main; Alembic migrations on deploy; header set asserted by CI test.
- Playwright suites (named by ARCH validation): fold-contract suite at 360×640 (`test_book_page_fold_contract_360x640`), axe-core a11y pass, no-JS crawl suite (NFR-16).
- Cutover runbook (first-class scripted artifact in `deploy/`): Search Console baseline pre-cutover → admin freeze → final legacy import → 301 map activation → DNS flip → post-cutover crawl validation (0 × 404); checklisted and re-runnable.
- Environments: local prod-like Compose for development; no separate staging droplet (owner zero-cost posture); the Ansible fresh-VPS + seed-restore path doubles as staging validation; the weekly restore test exercises the same machinery.
- pdf.js pin: pdfjs-dist 2.16.x legacy build in the sandboxed iframe (strict sandbox + CSP), opt-in on tap; CVE-2024-4367 containment documented; scheduled pin-review task tied to the NFR-15 device floor.
- Cart persistence: Zustand 5.x + persist middleware → localStorage, versioned schema with migrations, capped ~100 line items, store hydrates AFTER first paint; count badge via `aria-live`; the cart is the ONLY persisted client state; admin server state flows through loaders/hooks, never duplicated into Zustand.
- Forms: react-hook-form 7.92 wrapping React Aria fields for admin forms; checkout (4 fields) uses React Aria's own field state per the UX blur-validation and phone-hint rules.
- Bundle discipline: route-level splitting; CartSheet, JacketPairViewer, SummaryReader and pdf.js behind dynamic imports (pdf.js enters no bundle until the reader opens); fonts per UX spec (self-hosted, subset, ≤ 45 KB; preloaded set decided: Naskh 700 + Sans 600, remaining weights via `swap`); images server-generated (WebP + JPEG variants, srcset, explicit dimensions).
- WYSIWYG description: sanitized server-side on render against an allow-list, scoped to `.book-description`; plain-text excerpt derived separately for OG tags (a security surface, NFR-10).
- Implementation sequence (dependency-ordered, from ARCH Decision Impact Analysis): (1) repo init via starter commands → (2) schema + Alembic + change_log/analytics_events → (3) media ingest pipeline + watermarking → (4) builder + public templates + FR-2 contract validation at 360×640 → (5) auth/accounts + admin framework (actor attribution wired from the start) → (6) legacy migration + 301 map + cutover runbook → (7) observability + backups + ntfy + uptime probe → (8) cart → checkout → ledger (R2) → (9) R3 slots behind their pilot gates.
- Explicit rejections (architecture law — do not introduce in stories): Redis/Celery; request-time React SSR; TS-side SQL; event-sourcing machinery; JWT; RBAC/role trees; ClamAV; CAPTCHA; application-level DB encryption; GraphQL; WebSockets; WhatsApp/Twilio APIs; client-side totals as authoritative; CSS-in-JS runtime; a second router library; icon fonts; any third-party client-side tracker.

### UX Design Requirements

**From the UX Design Specification (Direction 1 «السجل الرسمي» locked; the spec governs all visible behavior):**

- UX-DR1: Dar Al Afak token layer as the single source of truth — brand scale sampled from the seal (`brand-500 #BE1348`, the authoritative sampled value superseding ≈ #A02B4C; brand-50/100/300/700/900), ink/paper neutrals (`paper`, `paper-tint`, `frame` #E8E9EB decorative-only, `ink`/`ink-muted`/`ink-faint`), semantic tokens (`stock-available`/`stock-on-order`/`stock-out`, success/warning/danger, `focus`), type scale (display/h1/h2/h3/body/body-lg/meta/label/micro), 4px spacing base; implemented as Tailwind v4 `@theme` CSS-first tokens in `packages/ui`; a component never hard-codes a hex — token edit, not component audit; no new hues without a stated purpose.
- UX-DR2: Typography system — Noto Naskh Arabic (reading: titles, description, bios, Passport records) + Noto Sans Arabic (UI: chips, buttons, breadcrumbs, labels, timestamps) + Source Serif 4 / Source Sans 3 (Latin: French titles as scholarly serif, Latin metadata); self-hosted on the same origin, subset (Arabic + Latin ranges only), `font-display: swap` with matched fallback, two preloaded above-fold weights (Naskh 400/700 + Sans 400/600), ≤ 45 KB above-fold font payload.
- UX-DR3: Direction 1 record language as the visual system — four-tier book-page hierarchy (Identity → Currency → Facts → Action, price at y=169); borders and rules instead of shadows/elevation (`frame` 1px borders, 3px `brand-500` inline-start rule on authoritative blocks); flat bordered cards, no rounded-xl/glassmorphism/drop shadows; one maroon emphasis per screen; facts stated in ruled RecordBlocks, never floating cards; no hero imagery above the fold; the legacy 9-field blurred-photo search form retired.
- UX-DR4: Phase 1 component kit (blocks everything else — the FR-2 contract): `RecordBlock` (plain/authoritative/tinted/flush variants), `StockChip` (available/on-order/out-of-print/notify — a dead end never appears alone), `AttributionLine` (published-by/distributed-for/co-published, one accessible string), `PriceTag` (legacy-familiar `70,00 د.م.` format, fixed retail), `Seal` (one SVG asset reused at 24px badge / 40px favicon / 1200×630 OG), `EditionPassport` (rule + badge + record line + successor link + archive line; states current/superseded/out-of-print/unlinked), `BookCard` (cover-as-hero, stock + edition chips, French titles `dir="ltr"` never truncated mid-word), `ThumbBar` (primary «اطلبه الآن» full-width 56px + secondary «انظر داخله» + shop phone tertiary; `<nav aria-label>`; safe-area inset).
- UX-DR5: Phase 2 components (visitor depth): `JacketPairViewer` (full-screen overlay; front/back/extra shots; pinch-zoom, swipe, counter «٢ / ٣»; focus + scroll restored on close), `SummaryReader` (pdf.js in titled iframe, watermarked PDF only; page nav + «الصفحة N من M» aria-live; states loading/reading/error/absent — absent renders no dead button), `DescriptionPanel` (tinted RecordBlock; sanitized WYSIWYG; own type scale 60–70ch measure; states present/absent/plain), `Breadcrumb` (legacy pink, RTL-mirrored), `StateStamp` (timestamped state marks), `WhatsNewShelf` (dated, newest-first, 30-day window, honest stock per entry), `SearchResultGroup` (labeled legal-structure groups with counts, `<section>` per group).
- UX-DR6: Phase 3 components (the order): `CartSheet` (bottom-sheet drawer ~85% height; items + quantity stepper + running total aria-live; states empty/open/updating/persisted; swipe-down or Escape closes), `OrderCard` (customer + tap-to-call phone + city + items + total + note + state row as radiogroup with `aria-pressed`; states new/contacted/prepared/done/cancelled-with-required-reason + stale flag announced not just colored; no confirmation dialogs — mis-tap corrected by next tap), `OrderQuickAddRow` (title search-as-you-type accepting free text, qty, price, phone, city, note, «أضف»; first focusable element on the Ledger; duplicate-order prompt «هل هذا الطلب موجود؟»), one-screen checkout form (React Aria fields + RecordBlock; cart summary + computed total above).
- UX-DR7: Phase 4 flows (the shop): clone-to-edition flow (clone resets stock to neutral, relation graph recomputed on publish — new edition inherits predecessor, old marked superseded), Scanner Bridge drop-zone, jacket-pair capture on the office phone (point, confirm, done — like adding a photo to a chat), media preview with the watermark visible before publish, publish reversible (unpublish → draft; failed publish leaves draft intact).
- UX-DR8: Phase 5 components (long tail): `PublishWithUs`, Gulf welcome mat, Edition Archive view, Restock Radar (R3).
- UX-DR9: Arabic string tables per component (NFR-18) — every one of the 20 components ships a co-located `strings.ts`; an inline Arabic literal in JSX is a review-blocking bug; no string concatenation that breaks RTL word order.
- UX-DR10: RTL invariant — RTL is the only build (admin included); logical properties only (`ms-`/`me-`, `ps-`/`pe-`, `text-start`, `inset-inline-start`); a physical-direction utility (`ml-`, `pr-`, `left-`) is a review-blocking bug; French metadata carries `dir="ltr" lang="fr"` on its own element, never transliterated, never truncated mid-word.
- UX-DR11: WCAG 2.1 AA gate (NFR-14) — axe-core (or equivalent) zero critical violations on every public route per release; manual keyboard pass on home, book, author, checkout, ledger (tab order, focus visibility, focus restoration after each overlay, skip-link first focusable); never color alone (every stock state and edition badge pairs color + Arabic label + icon; four-tier hierarchy carried by size and weight, not hue).
- UX-DR12: Arabic screen-reader pass (NFR-14) — VoiceOver (iOS Safari) + TalkBack (Android Chrome) in Arabic on home, book, author, checkout, ledger; every interactive element carries an outcome-describing Arabic accessible name («اطلب هذا الكتاب», not «زر»); StockChip announces its full state («نفدت — طبعة 2024 متوفرة»); the Edition Passport announces its lineage as one coherent string; `aria-live="polite"` on cart count, running total, search result count; `role="alert"` on errors; the order confirmation is `aria-atomic` (read as one complete promise).
- UX-DR13: Overlay dialog pattern (WCAG 2.1 modal dialog applied to JacketPairViewer, SummaryReader, CartSheet) — `role="dialog"`, `aria-modal="true"`, focus trapped, Escape + explicit close + platform gesture dismiss, background `inert`, focus moves to first meaningful control (not the close button), exact scroll position AND focus restored to the trigger on close; no navigation inside an overlay; `100dvh` not `vh`.
- UX-DR14: Button hierarchy — one primary action per surface (review-blocking); primary (filled `brand-500`, white label, 2px radius) / secondary (transparent, 1px `brand-500` border, `brand-700` label) / tertiary (text link, `ink-muted`); hover `brand-700`, active `brand-900`, ≤ 200 ms; disabled buttons replaced by their fallback action, never shown disabled-empty; native `<button>` for actions, `<a>` for navigation; targets ≥ 44px everywhere, ≥ 56px in the thumb bar and the admin; focus ring 2px `ink` with 2px offset, never the brand color alone.
- UX-DR15: Feedback grammar — honesty over reassurance; four tones (success/info/warning/danger) each with icon + Arabic label, never color alone; toasts for transient confirmations only (4 s auto-dismiss, never the sole copy of something important); persistent feedback lives in the record as a timestamped `StateStamp` (nothing depends on memory); errors state cause and next step in Arabic («الملف أكبر من 15 ميغابايت. صوّره من جديد أو اختر ملفًا أصغر.») — never a code, never a stack trace, never «حدث خطأ»; the order confirmation states the human promise explicitly («طلبك أُرسل. سنتصل بك اليوم على الرقم 06 XX XX XX XX.») — the DR-4 moment.
- UX-DR16: Form patterns — visible Arabic labels above fields (never placeholder-as-label); 48px fields, 1px `frame` border, focus = 2px `ink` border; one column always (a two-column RTL form is a trap); validate on blur, re-validate on submit, never per-keystroke; the one live exception is the phone field's format hint («06X XX XX XX» as a hint, error only on submit); never clear a field on error; submit never disabled (a failed submit preserves every field and scrolls to the first error); submit busy state «جارٍ الإرسال…» is the only disabled control during submission; required marked with the word «مطلوب»; `aria-describedby` + `aria-invalid`; `autocomplete` set correctly (`tel`, `name`, `address-level2`).
- UX-DR17: Empty & loading states — an empty state is a page, not a gap: search echoes the query («لا نتائج لـ "القانون الجنائي"») + three category links + browse CTA; shelf («لا إصدارات جديدة في الثلاثين يومًا الأخيرة») + browse CTA; cart («سلّتك فارغة») + «تصفّح الإصدارات» (never a disabled checkout button); ledger («لا توجد طلبات اليوم») with the quick-add row still ready; empty regions are `role="status"` announced on load; skeletons match final geometry exactly (`paper-tint` blocks); never a spinner where content is prerendered — a spinner above the fold on a public page is a bug.
- UX-DR18: Responsive breakpoint system — mobile-first, `min-width` queries only: 320px floor (cover shrinks first, never the facts; no horizontal scroll at 320px or 200% zoom) · 400px (book page 2-up micro-grid) · 640px (card grid 3-up, gutters 24px) · 768px (admin Ledger two-up, cart docks as side sheet) · 1024px (book page two columns + thumb bar becomes sticky action rail — same DOM, reading order untouched; card grid 4-up) · 1280px (content caps at 1200px); the FR-2 contract verified at 360×640 AND every larger breakpoint; no breakpoint removes information; touch targets only grow.
- UX-DR19: Reflow, zoom, and motion — layout holds at 200% zoom and 320px width (WCAG 1.4.10) with flexible tier heights, not hard pixels; all transitions ≤ 200 ms and disabled under `prefers-reduced-motion`; no parallax, no auto-advancing carousel, no entrance animation above the fold; forced colors (Windows High Contrast) supported — labels and icons carry the meaning independently.
- UX-DR20: Print development — print stylesheet for the packing slip (drops chrome, keeps the record: items, total, shop contact) and the Edition Passport (bordered monochrome document, seal black on white) — the same Passport visual language, reused in print.
- UX-DR21: Share surfaces as designed products — per-book OG card with cover JPEG variant (WhatsApp-safe, avoiding WebP unfurl quirks) + server-derived plain-text excerpt + Arabic title + author; Twitter cards; `Seal` SVG reused at badge/favicon/OG sizes; WhatsApp unfurl verified on Android and iOS (FR-7).
- UX-DR22: Performance discipline in the UI layer — the above-fold payload is HTML + CSS + the cover image, nothing else; CartSheet, JacketPairViewer, SummaryReader hydrate lazily and never block first paint; every new component measured against the ≤ 1 MB first-view + LCP budgets before merge (release blocker, not warning); no icon fonts (inline SVG); images with explicit dimensions, srcset, `loading="lazy"` below the fold only.
- UX-DR23: Admin is Arabic RTL throughout (Zero-Nephew principle) — Order Card states in the shop's own words (تم التواصل / تم التجهيز / تم); no developer vocabulary anywhere; staff effort budgets are the spec: WhatsApp/phone order ≤ 30 s, new edition < 5 min, customer deletion one action, uncontacted order flags at 4 working hours; ledger designed for the counter tablet (≥ 56px targets, sound, one-tap actions).
- UX-DR24: Anti-patterns forbidden (review-blocking): e-commerce theater (fake urgency, countdowns, "X people are viewing", star-rating clutter); account walls and cart nagging; hero search forms; download-wall moats and attachment language («تحميل الملف» as a bare link); dashboard cosplay in the admin; LTR assumptions and mid-word French truncation.
- UX-DR25: Testing strategy (per release) — three reference devices (2016-era Android, modern Android, recent iPhone) + throttled-3G real-device network testing asserting the FR-2 field-by-field contract; counter tablet 1024×768 both orientations (admin); the browser matrix of NFR-15; automated axe-core gate; manual keyboard pass; Arabic screen-reader pass (UX-DR12); reflow + forced-colors + color-blindness checks; Lighthouse CI + ≤ 1 MB network capture weekly; five-user usability round from the PRD personas including at least one screen-reader user if reachable (else the manual pass is the substitute, and it is not optional).

### FR Coverage Map

| FR | Epic | Coverage |
|---|---|---|
| FR-1 | Epic 1 | Browse the catalog — paginated, filterable, indexable listing pages |
| FR-2 | Epic 1 | The five-second answer — nine fields above the fold at 360×640 |
| FR-3 | Epic 1 | Supersedes/superseded-by one-tap links; acyclic graph enforced |
| FR-4 | Epic 1 | Look inside — watermarked summary in ≤ 2 taps |
| FR-5 | Epic 1 | Author pages with photo, bio, works, canonical shareable link |
| FR-6 | Epic 1 | Legal-structure search, grouped results, honest empty state |
| FR-7 | Epic 1 | OG share cards — clean WhatsApp unfurls on Android and iOS |
| FR-8 | Epic 1 | Edition Archive — superseded editions public, marked non-current |
| FR-32 | Epic 1 | What's-new shelf — dated, newest-first, 30-day window, indexable |
| FR-9 | Epic 2 | Clone-to-new-edition with zero orphan fields |
| FR-10 | Epic 2 | Jacket-pair capture + Scanner Bridge ingest, auto watermark |
| FR-11 | Epic 2 | Arabic-first RTL forms, autocomplete-first pickers |
| FR-12 | Epic 2 | Three-state stock per edition, public on next load |
| FR-13 | Epic 2 | Named staff accounts, TOTP-only, `can_manage_users` flag, attribution — **split into 3 stories: sign-in / account management / recovery** |
| FR-14 | Epic 3 | Legacy data remap with 100% reconciliation, dry-run report |
| FR-15 | Epic 3 | Legacy media → watermarked jacket pairs + summaries |
| FR-16 | Epic 3 | Single-hop 301 map, validated (live execution + Search Console verification in Epic 4) |
| FR-17 | Epic 5 | Account-free cart, survives reload, fixed-price totals |
| FR-18 | Epic 5 | One-screen checkout or prefilled WhatsApp, server-computed total |
| FR-19 | Epic 5 | One Order Ledger across web/WhatsApp/phone |
| FR-20 | Epic 5 | Three taps of truth with timestamps + 4-working-hour flag |
| FR-21 | Epic 5 | Parrot: tablet sound + ntfy push + email within 60 s |
| FR-22 | Epic 5 | Tap-to-act phone links (call / WhatsApp) |
| FR-23 | Epic 5 | Returning-customer history by phone number |
| FR-24 | Epic 5 | Printable packing slip carrying the computed total |
| FR-25 | Epic 5 | Gulf welcome mat with tracked contact taps |
| FR-26 | Epic 6 | Restock Radar — full change log since last visit |
| FR-27 | Epic 6 | One-tap social post per published book |
| FR-28 | Epic 6 | Stand QR posters with per-event tracking |
| FR-29 | Epic 6 | Search-inside — 50-book pilot gate, raw text never exposed |
| FR-30 | Epic 6 | Publish-With-Us path with WhatsApp inquiry |
| FR-31 | Epic 6 | Campaign-tagged shelf URLs, reported separately |

**All 32 FRs mapped — zero orphans.**

**NFR homes (cross-cutting enforcement, not single-epic property):**

| NFR | Home |
|---|---|
| NFR-1, NFR-2, NFR-3 | Blocking per-story budget gates from Epic 1 onward (CI-enforced; a story that breaks the budget is not done) |
| NFR-4, NFR-5 | Epic 4 (pre-launch load tests at 100 concurrent; search latency built in Epic 1, measured at launch) |
| NFR-6 | Epic 4 (external probe + on-box health plane) |
| NFR-7 | Epic 4 (backups → OneDrive, weekly restore test, admin status screen) |
| NFR-8 | Watermark invariant at every ingest surface (Epics 1–3) + monthly 5% audit job (Epic 1 pipeline, scheduled in Epic 4) |
| NFR-9 | Epic 4 (Caddy TLS, external scan) |
| NFR-10 | Epic 1 media pipeline (validation + content sniffing), applied at every upload surface |
| NFR-11 | Epic 5 (three-channel 60-second parrot, measured over 10 consecutive orders) |
| NFR-12 | Epic 2 (timed trials: each staff member, 3 editions, before R1 sign-off) |
| NFR-13 | Epic 2 onward (owner's monthly help-request count target 0; ops wrappers land in Epic 4) |
| NFR-14, NFR-15, NFR-18 | Blocking per-story gates on every UI story (axe-core, three reference devices, Arabic string tables, logical properties); manual-pass homes: Story 1.11 (R1 pages), Story 5.10 (checkout + ledger), Epic 6 release sign-off (R3 surfaces) |
| NFR-16 | Epic 1 (prerender by construction; no-JS crawl suite) |
| NFR-17 | Epic 5 (one-action deletion, anonymization job, backup propagation test) |

**UX-DR homes:** the UX spec's own 5-phase component roadmap maps onto the epics — Phase 1–2 → Epic 1, Phase 4 → Epic 2, Phase 3 → Epic 5, Phase 5 → Epic 6; the invariant set (UX-DR1–3, UX-DR9–22) applies per story as blocking review gates; print (UX-DR20) spans Epic 1 (Edition Passport) and Epic 5 (packing slip); testing strategy (UX-DR25) anchors every release sign-off.

## Epic List

### Epic 1: The Five-Second Answer — Public Catalog Relaunch

A visitor arriving from Google, a WhatsApp share, or a QR poster gets the complete answer on any book page — title, cover, author(s), edition number, print date, honest stock state, fixed retail price, publisher attribution, order path — above the fold at 360×640 on weak 3G — and can browse the paginated catalog, follow one-tap edition links into the Edition Archive, look inside the watermarked summary, visit author pages, search grouped by legal structure, share links that unfurl cleanly, and browse the dated what's-new shelf. **Story 1.1 is repository initialization via the architecture's starter commands — the mandated first implementation story.** The epic carries the catalog-domain schema + Alembic + `change_log`/`analytics_events` substrate, the one media ingest pipeline with the day-one watermark invariant, the design tokens + Phase 1–2 component kit, the event-triggered builder/prerender, and CI with blocking performance/a11y/no-JS gates. Developed against seed content; real catalog volume arrives with Epic 3.

**FRs covered:** FR-1, FR-2, FR-3, FR-4, FR-5, FR-6, FR-7, FR-8, FR-32

### Epic 2: The Five-Minute Edition — Frictionless Admin & Named Staff Accounts

Chafika or Mohcine signs in as themselves with a 6-digit authenticator code and gets a new edition live in one sitting — clone the previous edition, shoot the jacket pair on the office phone, drop the summary scan into the Scanner Bridge (auto cleanup + watermark), review the watermarked preview, publish — every change attributed to the acting account, every form Arabic-first RTL with autocomplete-first pickers, every stock state honest. The boss and the uncle manage helper accounts through a single `can_manage_users` flag; every lockout — staff lost phone or locked-out owner — recovers self-serve with zero developer involvement. FR-13 is split into three stories up front (sign-in / account management / recovery).

**FRs covered:** FR-9, FR-10, FR-11, FR-12, FR-13

### Epic 3: The Seamless Inheritance — Legacy Migration & SEO Preservation

The owner moves the legacy Django catalog into the new system without losing a record, a media asset, or a Google ranking: the import remaps books-as-unique-editions (authors M2M, categories, dimensions, stock states) with 100% record-count reconciliation and a dry-run report that lists every skipped row; every cover and summary migrates through the watermarking ingest pipeline; a validated single-hop 301 map covers every legacy book URL; and the cutover runbook — Search Console baseline, admin freeze, final import, 301 activation, DNS flip, post-cutover crawl — is scripted, checklisted, and rehearsed end-to-end before the live execution in Epic 4.

**FRs covered:** FR-14, FR-15, FR-16

### Epic 4: The Zero-Nephew Launch — Production Platform & Owner-Run Operations

The shop is live on a single droplet the owner controls without a developer: one-command deploy and restore, daily backups rotated locally and synced to the shop's own OneDrive with a weekly automated restore test and admin-visible status, self-hosted metrics/logs/dashboards plus a free external uptime probe, blocking performance gates proven under pre-launch load (p95 ≤ 200 ms pages, ≤ 1 s search at 100 concurrent), A-grade auto-renewed TLS — and the cutover executed per the rehearsed runbook with Google rankings preserved (baseline → freeze → import → 301 → flip → crawl validation). No new FRs: this epic executes FR-14..16's live cutover and owns the operational NFRs (SC-4/NFR-13's home).

**FRs covered:** none new (live execution of FR-14..16; NFR-4/5/6/7/9/13)

### Epic 5: Orders Without Ceremony — Release 2

Gated by the R1 decision gate (catalog relaunched, rankings intact, team confident) and the owner's completed CNDP prior declaration (DR-3): a customer gathers books into an account-free cart that survives reloads and computes totals from fixed prices, then checks out in one screen (name, phone, city, note) or sends the order as a prefilled WhatsApp message; every order — web automatic, WhatsApp and phone staff-entered in ≤ 30 seconds — lands in one Order Ledger that sounds on the tablet, pushes through self-hosted ntfy, and emails within 60 seconds; the shop closes each order with three taps of truth (contacted → prepared → done/cancelled) with stale orders self-flagging at 4 working hours, recognizes returning customers by phone number, prints packing slips carrying the computed total, and serves Gulf buyers the welcome mat. Customer data stays minimal — name, phone, city, note — deletable in one staff action, anonymized after 24 months, with deletion propagating to backups.

**FRs covered:** FR-17, FR-18, FR-19, FR-20, FR-21, FR-22, FR-23, FR-24, FR-25

### Epic 6: Demand Creation & the Moat — Release 3

Gated by R2 metrics proving the team trusts the order pipeline: returning visitors see "new since your last visit" — the full change log since their last visit, not the shelf's 30-day window — without an account; every published book generates its social post in one tap (per-channel format, ≤ 1 minute of staff effort); stand QR posters and Meta ad campaigns land on tracked URLs reported per event and per campaign; after the 50-book pilot meets its exit criterion (expected page hit in top-3 for ≥ 80% of a fixed 20-query Arabic test set), search-inside answers page-level queries over the summary corpus and opens the watermarked PDF without raw text ever reaching the browser; and prospective authors take the Publish-With-Us path into a WhatsApp inquiry.

**FRs covered:** FR-26, FR-27, FR-28, FR-29, FR-30, FR-31

## Epic 1: The Five-Second Answer — Public Catalog Relaunch

A visitor arriving from Google, a WhatsApp share, or a QR poster gets the complete answer on any book page — nine fields above the fold at 360×640 on weak 3G — and can browse the paginated catalog, follow one-tap edition links into the Edition Archive, look inside the watermarked summary, visit author pages, search grouped by legal structure, share links that unfurl cleanly, and browse the dated what's-new shelf. Story 1.1 is the mandated first implementation story. The epic carries the catalog schema + change-log substrate, the watermarking ingest pipeline, the design tokens + Phase 1–2 component kit, the event-triggered builder, and the blocking performance/a11y/no-JS gates. Developed against seed content; real catalog volume arrives with Epic 3.

### Story 1.1: Repository Initialization via the Starter Commands

As a **developer on dalfk-ng**,
I want **the composite scaffold initialized exactly per the architecture's starter commands, with the workspace, tooling floors, and CI skeleton in place**,
So that **every subsequent story builds on the boring, documented foundation the Zero-Nephew future depends on**.

**Acceptance Criteria:**

**Given** a fresh clone of the repository
**When** the architecture's initialization commands run (`pnpm create react-router@latest apps/web`; `pnpm create vite@latest apps/admin -- --template react-ts`; Tailwind v4 via `@tailwindcss/vite` into `packages/ui`; `uv init --python 3.13 server` with `fastapi[standard]`, `sqlalchemy>=2.1`, alembic, python-multipart, opentelemetry-instrumentation-fastapi, and dev pytest/httpx/ruff)
**Then** the workspace matches the architecture's tree (`apps/web`, `apps/admin`, `packages/ui`, `server/`, `deploy/`) and both `pnpm install` and `uv sync` succeed

**Given** the public site app
**When** its build configuration is inspected
**Then** `react-router.config.ts` enables prerender with `ssr:false`, and Vite `build.target` is pinned to RRv7's documented browser floor (Chrome 71 / Safari 12.1 / iOS 12.2) — the Vite default is explicitly overridden, and admin builds inherit the same floor

**Given** the server package
**When** `uv run uvicorn` starts the app factory
**Then** it serves a health route, loads `pydantic-settings` configuration, and fails fast on missing required settings

**Given** `deploy/compose.dev.yaml`
**When** the local prod-like stack runs
**Then** app + Caddy + builder start together and serve a placeholder page over local TLS from the checked-in Caddyfile

**Given** a push to `main`
**When** CI runs
**Then** lint (ruff + oxlint/eslint) → typecheck (tsc + pyright) → unit tests → multi-stage Docker build (Node stage builds both frontends into a slim uv-based runtime) all execute and pass on the skeleton

**Given** `.env.example`
**When** read
**Then** every compose variable is documented with no secret committed, and the security-header set (HSTS, X-Content-Type-Options, Referrer-Policy, minimal Permissions-Policy, CSP, `X-Robots-Tag: noindex` on `/api` and `/admin`) is asserted by a CI test against the Caddyfile

**Given** the NFR-15 browser floor and the pinned Vite build target (which downlevels syntax only — it adds no API polyfills)
**When** the app runtime's floor mechanism is decided
**Then** it is named on the record: plugin-legacy-class core-web polyfills for post-ES2018 APIs in the app bundle (the pdf.js leg already carries its own via the 2.16 legacy pin), or the deliberate "prerender-first, interactivity enhanced" stance if the reference-device pass shows the floor holding without them — a decision, not an accident; React 18 is the documented fallback if React 19's runtime floor proves higher

### Story 1.2: Catalog Schema, Change-Log Substrate & Seed Fixtures

As a **developer on dalfk-ng**,
I want **the catalog-domain schema (books, editions, authors M2M, categories) plus the append-only `change_log` and `analytics_events` tables, under the naming convention with the acyclic relation rule enforced at save**,
So that **every downstream capability — attribution, the what's-new shelf, Restock Radar, analytics — reads one substrate and nothing silently mutates**.

**Acceptance Criteria:**

**Given** a fresh database
**When** `alembic upgrade head` runs
**Then** `books`, `editions`, `authors`, `book_authors` (M2M), `categories` + relations, `change_log`, and `analytics_events` exist under the architecture's convention (plural snake_case tables, snake_case columns, `<singular>_id` FKs, `ix_<table>_<column>` indexes, adjective booleans) — and no unrelated tables (orders/staff arrive with their own epics)

**Given** an edition's fixed retail price
**When** stored
**Then** it is integer centimes (7000 = 70.00 MAD); no float column exists anywhere near money

**Given** a superseding relation that would create a cycle (A supersedes B while B supersedes A)
**When** the save is attempted through the catalog service
**Then** it is rejected with a plain-language error and no row is written — the relation graph is enforced acyclic (FR-3)

**Given** any catalog mutation through a service
**When** it commits
**Then** a `change_log` row exists with a past-tense event name (`edition_published`, `stock_changed`, …), `actor_id` (nullable until accounts exist; seed/automation writes as `system`), `occurred_at`, and a flat JSON payload — never embedded objects; a mutation without a log row is a test failure

**Given** the development environment
**When** the seed script runs
**Then** a representative catalog loads repeatably: ≥ 30 books across categories, mixed Arabic/French titles, edition chains with successor relations, and all three stock states represented — the fixture set downstream stories' tests build on

### Story 1.3: Watermarking Media Ingest Pipeline & Monthly Audit

As a **visitor**,
I want **every published scan watermarked at ingest — before storage, zero manual steps, no staff bypass**,
So that **the Filigrane Fortress holds from day one (DR-1) and the moat never leaks**.

**Acceptance Criteria:**

**Given** an uploaded image (JPEG/PNG/WebP ≤ 15 MB)
**When** ingested
**Then** magic-byte content validation passes, Pillow strips metadata, resizes to the UX breakpoints, applies the seal watermark, and stores WebP + JPEG variants hash-versioned under `/media/books/{book_id}/cover-front.{hash}.webp` (the hash is the cache-buster, never a query string)

**Given** an uploaded summary PDF (≤ 50 MB)
**When** ingested
**Then** pikepdf parse-verification passes, the watermark is stamped on **every page**, the file is linearized, a Ghostscript downsampling pass brings served summaries toward the ≤ 5 MB median, and it is stored hash-versioned

**Given** a malicious, corrupted, or oversized upload
**When** content sniffing or limits fail
**Then** the job is rejected with the Arabic plain-language error envelope (cause + next step; never a code, stack trace, or «حدث خطأ») and nothing is stored (NFR-10)

**Given** an ingest job
**When** it runs
**Then** its status is visible in the `ingest_jobs` table (pending/processing/done/failed with retry), the runner process alone writes status while pool workers return results (one-writer discipline), and an interrupted job resumes or retries after restart without corrupting state

**Given** any successfully ingested asset
**When** inspected
**Then** a `change_log` audit row records the ingest and an automated per-ingest check verifies the watermark is present — 100% at ingest, not a sample (NFR-8)

**Given** the monthly audit job (`services/media/audit.py`)
**When** its APScheduler trigger fires
**Then** a random 5% of published assets is checked for watermark presence and the result is logged for the admin status surface (Epics 2/4 consume it)

**Given** any code path that could store a published scan
**When** audited
**Then** no route bypasses the pipeline — it is the only writer of the media volume

### Story 1.4: Design Tokens, RTL Root & the Phase 1 Component Kit

As a **visitor**,
I want **the Dar Al Afak visual language — seal-sampled maroon tokens, scholarly Arabic type, RTL-native layout, and the eight contract components**,
So that **every page I open reads as a dignified official record and loads fast on my cracked Android**.

**Acceptance Criteria:**

**Given** `packages/ui`
**When** the token layer is inspected
**Then** the brand scale (brand-50…900 from the sampled `#BE1348`), ink/paper neutrals (`frame` documented decorative-only), semantic tokens (`stock-available/on-order/out`, success/warning/danger, focus), the type scale (display → micro), and the 4px spacing base live in Tailwind v4 `@theme` CSS as the single source of truth — and no component hard-codes a hex (lint-enforced)

**Given** the root layout
**When** rendered
**Then** `<html lang="ar" dir="rtl">`, the skip-to-content link is the first focusable element, fonts are self-hosted subsets with `font-display: swap` and matched fallbacks, the decided preload set is named — **Noto Naskh Arabic 700 (display title) + Noto Sans Arabic 600 (CTA/labels)**, with Naskh 400 and Sans 400 arriving via `swap` — and the measured compressed above-fold font payload is ≤ 45 KB; recorded fallback if measurement exceeds it: trim the preload set or explicitly re-baseline the sub-budget, with the ≤ 1 MB first-view gate (Story 1.11) always governing

**Given** each Phase 1 component — RecordBlock, StockChip, AttributionLine, PriceTag, Seal, EditionPassport, BookCard, ThumbBar
**When** rendered across its spec'd states and variants
**Then** anatomy and behavior match the UX spec (e.g., StockChip never renders color-only — always label + icon, and out-of-print always renders with its successor next step; ThumbBar is a `<nav aria-label>` with 56px targets, primary/secondary/tertiary hierarchy, and safe-area insets; EditionPassport renders all four states incl. `unlinked` — archive line without a broken anchor)

**Given** each component
**When** its source is inspected
**Then** a co-located `strings.ts` carries its Arabic strings — an inline Arabic literal fails the lint rule (NFR-18)

**Given** the component suite's CSS
**When** audited by the CI check
**Then** logical properties only — a physical-direction utility (`ml-`, `pr-`, `left-`) is a blocking failure

**Given** any token-dependent surface
**When** contrast is re-measured
**Then** the spec'd ratios hold: brand-500 on paper 6.22:1, ink 17.40:1, stock tokens ≥ 5.02:1, focus ring 2px `ink` with 2px offset — never the brand color alone

### Story 1.5: Builder, Internal API & the Browsable Catalog

As a **visitor**,
I want **catalog and category pages complete in the initial HTML — paginated, filterable by stock, indexable, fast**,
So that **I can browse the whole catalog on weak 3G and Google crawls everything**.

**Acceptance Criteria:**

**Given** the builder container
**When** a catalog event lands (publish / unpublish / stock change / ingest complete)
**Then** a debounced `react-router build` runs against the live DB through `/api/internal/*` (read-only, compose-network-only, never exposed by Caddy) and writes the static volume Caddy's `file_server` serves — the decided server of record for web-static and media; FastAPI stays API + admin only — one implementation of each query in Python, no TS-side SQL

**Given** catalog, category, and author listing pages
**When** rendered
**Then** each lists its books paginated ≤ 24/page as a BookCard grid — 2-up @360px, 3-up @640px (24px gutters), 4-up @1024px+ (12-column grid, 1200px content cap) — and the stock-state filter returns correct sets

**Given** any listing page
**When** loaded with JavaScript disabled
**Then** full content — cards, stock chips, prices, pagination links — is present in the initial HTML

**Given** rebuilt pages
**When** fetched
**Then** hashed assets carry immutable `Cache-Control`, HTML carries short-TTL/ETag, and a publish or stock event is reflected publicly within the rebuild window (~1–3 min at catalog size — FR-12's freshness contract)

**Given** the site root
**When** crawled
**Then** the XML sitemap lists canonical URLs, every public route carries a canonical link, and the legacy pink breadcrumb renders RTL-mirrored with the legacy path structure

**Given** an empty category
**When** visited
**Then** an honest empty state appears — a dated statement plus a browse CTA, never a blank area

### Story 1.6: The Book Page — the FR-2 Contract & Edition Truth

As a **visitor on a phone (Youssef on weak 3G / Maître Benkirane between meetings)**,
I want **the full answer — nine fields above the fold, edition truth one tap deep, and an honest order path**,
So that **I know what this book is, which edition is current, and how to get it — without scrolling or calling**.

**Acceptance Criteria:**

**Given** a seeded book page at 360×640
**When** the fold-contract suite (`test_book_page_fold_contract_360x640`) runs a field-by-field check
**Then** all nine FR-2 fields — title, cover, author(s), edition number, print date, stock state, fixed retail price, publisher attribution, order path — sit above the fold, verified across the 50-title fixture set

**Given** the same page at every larger breakpoint (400px micro-grid → 1024px two-column with sticky action rail → 1280px content cap)
**When** re-measured
**Then** the contract still holds — no breakpoint hides a fact the 360px view shows, and the DOM reading order is identical between mobile and desktop

**Given** a current edition's EditionPassport
**When** rendered
**Then** the seal badge «الطبعة الحالية» shows and no successor link appears

**Given** a superseded edition
**When** its page renders
**Then** the non-current badge «غير محدّثة», a working one-tap successor link, and the dated archive line («القانون كما كان عليه في [عام]») appear — it is never presented as current (FR-8)

**Given** a superseded edition whose successor relation is missing
**When** its page renders
**Then** the archive line renders without a link — never a broken anchor

**Given** the attribution field
**When** rendered
**Then** the AttributionLine distinguishes «صدر عن دار الأفق» from «نُشر لـ [X]» per the stored attribution kind

**Given** the ThumbBar in R1 (pre-cart)
**When** used
**Then** the primary action presents the order path as a request — shop phone (`tel:`) and WhatsApp tap-to-chat — with plain "we confirm by phone/WhatsApp" framing (DR-4); no surface implies payment or instant fulfillment

**Given** a printed book page
**When** a staff member prints it
**Then** the print stylesheet renders the Edition Passport as a bordered monochrome record (seal black on white) with page chrome dropped

### Story 1.7: Look Inside & the Inspectable Book

As a **visitor**,
I want **to judge the physical book before deciding — flip the jacket, read the watermarked summary, and read the publisher's description properly typeset**,
So that **I never order a book I couldn't inspect**.

**Acceptance Criteria:**

**Given** a book with a jacket pair
**When** the cover image is tapped
**Then** the JacketPairViewer opens full-screen (front / back / extra shots, swipe, pinch-zoom, counter «٢ / ٣»); Escape or close dismisses it and restores the exact scroll position and focus to the trigger; a failed image load keeps its fixed aspect ratio (no layout shift)

**Given** a book with a summary scan
**When** «انظر داخله» is tapped
**Then** the SummaryReader opens in-page — pdf.js 2.16.x legacy pin inside the sandboxed iframe (strict sandbox attributes + CSP), serving the already-watermarked PDF at page 1 — reachable in ≤ 2 taps from the book page, with a quieter second link at the end of the description

**Given** a book with no summary
**When** the page renders
**Then** the look-inside action is simply not rendered (no dead button); given a failing PDF, a plain-language error plus phone fallback appears

**Given** the DescriptionPanel
**When** the WYSIWYG description renders
**Then** it is sanitized server-side by nh3 against the allow-list (`p ul ol li strong em br a[href]`), scoped to `.book-description`, and the XSS-fixture suite (`test_description_sanitizer_xss_fixtures`) passes — `script`, `style`, event handlers, `iframe`, `object`, and inline `style` stripped (NFR-10)

**Given** the panel's typography
**When** read
**Then** it carries its own RTL type scale, a 60–70 character measure, correct-side list markers, and no mid-word-truncated French strings; absent description → no panel; plain text → a single styled paragraph

**Given** both full-screen overlays (JacketPairViewer and SummaryReader)
**When** keyboard-tested
**Then** `role="dialog"`, `aria-modal`, focus trap, inert background, and focus/scroll restoration all pass — the WCAG 2.1 dialog pattern (the CartSheet in Story 5.4 will reuse this exact pattern)

### Story 1.8: Author Pages & the Share/SEO Surfaces

As a **law professor who shares links (and every visitor who forwards one)**,
I want **dignified author pages and links that unfurl beautifully in chat**,
So that **sharing becomes distribution and authors promote their own pages**.

**Acceptance Criteria:**

**Given** an author with ≥ 1 book
**When** their page is visited
**Then** photo, bio, and all works with their editions are listed (BookCard grid with the same responsive discipline: 2-up / 3-up / 4-up) at a canonical shareable URL — every author in the catalog has a page (FR-5)

**Given** an author page
**When** loaded with JavaScript disabled
**Then** full content is present in the initial HTML

**Given** any book or author page
**When** its head is inspected
**Then** a unique Arabic title + meta description (server-derived plain-text excerpt — never raw WYSIWYG), `og:image` = the cover's JPEG variant (WhatsApp-safe), Twitter cards, and the Seal favicon render

**Given** a shared book link
**When** pasted into WhatsApp on the Android and iOS reference devices
**Then** the preview unfurls with cover + Arabic title + author on both platforms (FR-7 verified)

**Given** a book page
**When** its structured data is inspected
**Then** edition-aware schema (edition number, print date) is present for SERP snippets

### Story 1.9: Legal-Structure Search

As a **practitioner**,
I want **search results grouped the way the law is structured — the code, its commentaries, related doctrine**,
So that **I see the structure of the law, not a score**.

**Acceptance Criteria:**

**Given** the FTS5 index
**When** built over the catalog
**Then** unicode61 tokenization + Arabic normalization (tashkeel stripped, alef forms folded) apply at both index and query time — «القانون» matches «القانونُ» and folded alef variants

**Given** an exact-match Arabic query for a code
**When** submitted through the header field (expanding full-width on tap on mobile; query in the URL, shareable and crawlable)
**Then** `/api/search` returns results grouped by legal-structure facet with labeled sections + counts (the code, its commentaries, related doctrine) (FR-6)

**Given** the full migrated-scale catalog at 100 concurrent users
**When** the search path is load-tested
**Then** p95 ≤ 1 s (NFR-5 — measured result recorded as an Epic 4 launch-checklist item)

**Given** a query with no results
**When** the results page renders
**Then** the empty state echoes the query («لا نتائج لـ "…"»), offers 3 category links plus a browse CTA, and is announced via `role="status"`

**Given** the search rate limit
**When** 60 requests/min/IP is exceeded
**Then** excess requests are throttled gracefully, never a crash or a CAPTCHA

### Story 1.10: The What's-New Shelf

As a **returning bookshop owner (Haj Larbi)**,
I want **a dated what's-new listing of the latest editions and restocks — bounded, honest, always current**,
So that **I can plan a restock without an account or a phone call**.

**Acceptance Criteria:**

**Given** `change_log` events (`edition_published` + `stock_changed` → available)
**When** the shelf renders
**Then** entries are dated, newest first, bounded to the last 30 days, each showing the book's current honest stock state, each one tap from its book page

**Given** the home page
**When** visited
**Then** the shelf sits on it, prerendered and indexable like the rest of the catalog; given any catalog or category page, the shelf is reachable in one tap

**Given** a change older than 30 days
**When** the shelf renders
**Then** it is excluded — the window is honored (the R3 Restock Radar's full-history read is deliberately a different, later surface)

**Given** no changes within 30 days
**When** the shelf is visited
**Then** the honest empty state («لا إصدارات جديدة في الثلاثين يومًا الأخيرة») plus a browse CTA appears

**Given** desktop breakpoints
**When** the shelf renders at 640px / 1024px+
**Then** it follows the grid discipline (3-up / 4-up) within the home layout

**Given** a new edition publish or a stock return to available
**When** the debounced rebuild completes
**Then** the shelf reflects it in the same freshness window as the catalog

### Story 1.11: Performance, Accessibility & No-JS Gate Hardening

As a **visitor on a cracked 2016-era Android — including screen-reader users**,
I want **every public page fast, accessible, and complete without JavaScript — enforced as a blocking gate**,
So that **dignity holds on my device, whatever it is**.

**Acceptance Criteria:**

**Given** a pull request touching public surfaces
**When** CI runs
**Then** the blocking gates pass or the merge is refused: Lighthouse mobile ≥ 90 (home, catalog, and the 10 most-visited book-page fixtures), LCP ≤ 2.5 s under simulated mobile throttling, and a ≤ 1 MB compressed first-view network capture on those pages (NFR-1/2/3 as mechanical law)

**Given** all public routes
**When** the axe-core Playwright suite runs
**Then** zero critical violations (NFR-14 automated gate)

**Given** the 100 most-visited seeded URLs
**When** the scripted no-JS crawl runs
**Then** complete HTML — title, cover, stock, edition fields — is present on every URL (NFR-16 launch evidence; the crawl is scheduled monthly from here)

**Given** the fold-contract suite
**When** run at 360×640 and at every larger breakpoint
**Then** the FR-2 field check passes at all sizes — the contract never regresses on the way up

**Given** the three reference devices (2016-era Android, modern Android, recent iPhone) on a throttled-3G profile
**When** the manual pass runs
**Then** pages are fully functional and the field check passes on-device — including an explicit hydration smoke check on the iOS 12 reference device: the app's interactivity (cart badge, overlay open, search field) comes alive after the prerendered paint — the checklist is recorded for release sign-off (NFR-15)

**Given** the Arabic screen-reader pass
**When** VoiceOver (iOS Safari) and TalkBack (Android Chrome) traverse home, book, and author pages
**Then** interactive elements announce outcome-named Arabic labels, the StockChip announces its full state («نفدت — طبعة 2024 متوفرة»), the Edition Passport reads as one coherent lineage string, and focus order follows the RTL reading order

**Given** reflow and forced-colors checks
**When** run at 320px width, 200% zoom, and Windows High Contrast
**Then** no horizontal scrolling and no meaning lost — labels and icons carry every state independently

### Story 1.12: CSP & Hydration Repair

> **Added 2026-11-23 — sprint change proposal** (owner-discovered blocker: Caddy's CSP blocked RR7's inline hydration scripts site-wide; see sprint-change-proposal-2026-11-23.md). HARD GATE: lands before any interactive public story (1.15/1.16), before Epic 5, and before the flip (Story 4.6).

As a **visitor on any device**,
I want **the site interactive — menus, jacket flip, search**,
So that **the site behaves like a site, not a brochure**.

**Acceptance Criteria:**

**Given** the amended architecture decision (Transport & security headers, 2026-11-23), **When** the Caddy CSP is emitted in `deploy/compose.dev.yaml` and the production config templates, **Then** `script-src` carries `'unsafe-inline'` beside `'self'` with a dated justification comment, and every other directive is byte-identical to today's

**Given** the Story-1.1 CI security-header test, **When** it runs, **Then** it asserts the amended policy set — the assertion is updated, never deleted

**Given** the dev stack with real Caddy, **When** the headless probe (Playwright, the existing local pattern) loads `/search/?q=القانون`, **Then** book-result links render (> 0), the console records zero CSP violations, the mobile menu toggles, and the JacketPairViewer opens showing the back cover

**Given** any prerendered public page, **When** hydration completes, **Then** interactivity works (overlay open, search focus, menu)

**Given** the admin SPA served through Caddy under the amended policy, **When** the owner signs in and navigates, **Then** no new console errors appear

### Story 1.13: Compose-Smoke E2E Through Real Caddy

> **Added 2026-11-23 — sprint change proposal.** Closes the CI-blindness class (three strikes: Docker pair, 301 pattern, CSP — each passed CI while broken behind Caddy).

As a **the team**,
I want **CI to test through the real Caddy stack**,
So that **proxy-config bugs can never hide behind green again**.

**Acceptance Criteria:**

**Given** `deploy/scripts/compose-smoke.sh`, **When** run, **Then** it boots the real Compose stack (Caddy + app + builder) against a seeded data volume and executes the Playwright hydration probe of Story 1.12 (search links > 0, zero CSP errors, jacket viewer, mobile menu), exiting non-zero with the console log attached on failure

**Given** CI, **When** the workflow runs, **Then** a blocking job executes compose-smoke against built images — a Caddy regression fails the build

**Given** the script header, **When** read, **Then** it names the three strike-class bugs it exists to catch (the validate-against-the-real-stack lesson made mechanical)

**Given** the runtime budget, **When** measured, **Then** the smoke completes in ≤ 5 minutes

### Story 1.14: Author Photos & Bios

> **Added 2026-11-23 — sprint change proposal** (Ledger ④; verified scope: 70/989 photos — all 70 files present in `legacy_backup/media/` — and 493/989 non-empty bios).

As a **visitor and a sharing author**,
I want **author pages carrying the photos and bios the legacy site already had**,
So that **inheritance is complete, not partial**.

**Acceptance Criteria:**

**Given** the importer, **When** it runs against the dump, **Then** `photo` and `description` map to the author's `photo_path` and `bio`; the 70 referenced photo files are verified to exist before ingest — a missing file is reported, never silent

**Given** author portraits are not covers, **When** they enter the media pipeline, **Then** they flow through the ONE pipeline's validation + resize stages as a distinct media kind **without the seal watermark**, with audit rows written (DR-1's one-pipeline invariant preserved; only the watermark stage is skipped by kind)

**Given** the run report, **When** reconciliation prints, **Then** 70/70 photos and 493/493 non-empty bios reconcile 1:1; empty legacy values stay empty in the data

**Given** legacy bios may carry legacy markup, **When** stored, **Then** they are nh3-sanitized against the description allow-list

**Given** an author page, **When** rendered, **Then** the photo shows at fixed aspect (lazy-loaded) and the bio in the description typography; the 919 photo-less authors keep the existing placeholder behavior

**Given** the NFR-8 audit, **When** it runs over the migrated set + 70 new assets, **Then** 0 missing / 0 unwatermarked-cover exceptions

### Story 1.15: Infinite Scroll

> **Added 2026-11-23 — sprint change proposal** (Ledger ⑤; depends on Story 1.12).

As a **visitor browsing the catalog on a phone**,
I want **long listings to keep loading as I scroll**,
So that **browsing 2,100 books doesn't mean tapping page numbers**.

**Acceptance Criteria:**

**Given** a catalog/category/author listing, **When** the sentinel enters the viewport, **Then** the next page is fetched from the existing pagination data and appended as BookCards with an honest loading indicator, and the URL updates via `pushState`

**Given** JavaScript disabled, **When** any listing is crawled, **Then** pagination links remain complete in the initial HTML (NFR-16 unaffected — this is an enhancement, not a replacement)

**Given** appended results, **When** a screen reader listens, **Then** an `aria-live` region announces the addition politely; focus order and scroll restoration on Back remain correct

**Given** the performance gates, **When** compose-smoke + Lighthouse run, **Then** LCP/p95 budgets still pass

### Story 1.16: Search Autocomplete

> **Added 2026-11-23 — sprint change proposal** (Ledger ⑥; depends on Story 1.12).

As a **practitioner who types a few letters and expects the book**,
I want **suggestions as I type**,
So that **I reach the right book without formulating a full query**.

**Acceptance Criteria:**

**Given** `GET /api/suggest?q=…`, **When** queried, **Then** it returns top 5 books + 3 authors with the same Arabic normalization as search; p95 ≤ 100 ms measured

**Given** typing in the search box, **When** requests fire, **Then** they are debounced (~250 ms) and superseded requests are aborted via `AbortController` — no zombie UI updates

**Given** the suggestion popup, **When** used, **Then** it implements the RTL WCAG combobox pattern (`aria-expanded`, `aria-activedescendant`, arrow keys, Escape closes, focus returns to the input)

**Given** Enter or a tapped suggestion, **When** activated, **Then** navigation goes to `/search/?q=…` (book suggestion → book page); with JS disabled, Enter still submits the search form

**Given** the anti-abuse table, **When** tuned, **Then** `/api/suggest` gets its own 300/min/IP limit (60/min/IP is too tight for typing); `/api/search` keeps 60/min/IP

### Story 1.17: The About Page — the Company's Own Trust Surface
> **Added 2026-11-23 — owner request during the pre-Epic-4 accompaniment session.**
> No FR in the PRD covers it (the gap that let it slip); the legacy `daralafak.com/about`
> is a ranking, trust-bearing page the Story-3.1 301 map does **not** cover (that map is
> book URLs only). Complementary, not duplicative, with FR-30 (Epic 6): the
> Publish-With-Us inquiry path links to this page instead of re-explaining the company.

As a **visitor who has never heard of دار الآفاق المغربية**,
I want **the company's own page — who they are, since when, what they do, and what they stand for**,
So that **I trust the publisher behind the catalog before ordering by phone or WhatsApp**.

**Acceptance Criteria:**

**Given** `GET /about` with JS disabled, **When** the page serves, **Then** it carries the legacy content ground-truthed against `daralafak.com/about` (Lesson E: the legacy page is the authority, never memory) — the company description (founded 1990), رؤيتنا, رسالتنا, خدماتنا, قيمنا — complete in the initial HTML, Arabic RTL, WCAG AA

**Given** the public chrome, **When** any public page renders, **Then** the main nav offers «عن الدار» one tap away and the footer links /about alongside the other surfaces

**Given** SEO preservation, **When** the builder runs, **Then** /about is prerendered and listed in the sitemap (canonical `/about`, own title + Arabic meta description) — the legacy URL survives the 4.6 cutover with **no redirect needed**

**Given** the legacy page's images (the books photo), **When** migrated, **Then** they flow through the media pipeline like every other asset (watermark invariant is for book assets; the brand photo keeps its pipeline provenance)

**Given** the standing gates, **When** CI runs, **Then** the page passes the same no-JS, a11y and performance-budget gates as every public route (it adds no JS; it ships no new fonts)

<!-- Epic 1 stories complete -->

## Epic 2: The Five-Minute Edition — Frictionless Admin & Named Staff Accounts

Chafika or Mohcine signs in as themselves with a 6-digit authenticator code and gets a new edition live in one sitting — clone the previous edition, shoot the jacket pair on the office phone, drop the summary scan into the Scanner Bridge, review the watermarked preview, publish — every change attributed, every form Arabic-first RTL, every stock state honest. The boss and the uncle manage helper accounts through a single `can_manage_users` flag; every lockout recovers self-serve with zero developer involvement. FR-13 is split into three stories: sign-in (2.1), account management (2.6), recovery (2.7).

### Story 2.1: Named Staff Accounts & TOTP-Only Sign-In

As a **staff member (Chafika or Mohcine)**,
I want **to sign in to the admin as myself with just my account name and a 6-digit Google Authenticator code**,
So that **I never memorize or write down a password, and every change I make is attributed to me**.

**Acceptance Criteria:**

**Given** the Alembic migration for this story
**When** it runs
**Then** `staff_accounts` exists (account name, TOTP secret, `is_active`, `can_manage_users`, and — for the owner only — an Argon2id password hash); no roles/permissions table exists anywhere in the schema

**Given** a new staff account
**When** it is created
**Then** pyotp issues a per-account TOTP secret and `qrcode` renders the enrollment QR for Google Authenticator; no staff password field is settable anywhere

**Given** the login form
**When** a staff member submits account name + current 6-digit code
**Then** pyotp verifies within the accepted window and a server-side-signed session cookie is issued (HttpOnly, `Secure`, `SameSite=Strict`, ~12 h sliding expiry); no staff password prompt exists on any route; no JWT is used anywhere

**Given** 10 consecutive failed attempts on one account
**When** the next attempt arrives
**Then** the account is locked for 5 minutes with a plain Arabic message, independent of the login rate limit (5/min/IP via slowapi)

**Given** the owner bootstrap script
**When** run once on a fresh deployment
**Then** the boss account exists with an Argon2id password + `can_manage_users`, optionally TOTP-enrolled; he signs in with password (+ code if enrolled)

**Given** any authenticated mutation through a service
**When** it commits
**Then** `change_log.actor` carries the acting account — verified by an automated test on a representative mutation; a mutation without an attributed row is a test failure (FR-13's attribution clause, wired from day one)

### Story 2.2: Admin Framework & Arabic RTL Shell

As a **staff member**,
I want **a calm Arabic-RTL admin home with the catalog list — big targets, stable geometry, no dashboard cosplay**,
So that **I can work the catalog on the counter tablet in my own language**.

**Acceptance Criteria:**

**Given** the admin SPA (react-router declarative mode, served at `/admin/`)
**When** an unauthenticated user opens a protected route
**Then** they are redirected to the login route; authenticated routes render the RTL shell

**Given** the books list
**When** it loads
**Then** server state flows through router loaders / explicit fetch hooks — never copied into Zustand (architecture law) — and skeleton loading states match final geometry exactly (no layout jump; a refresh never flashes loading over existing rows)

**Given** the shell
**When** inspected
**Then** admin landmarks and Arabic labels render RTL, interactive targets are ≥ 56px per the UX spec, and no charts, widgets, or RBAC trees exist anywhere (anti-pattern guard)

**Given** navigation
**When** a surface's epic has not shipped (ledger, stats)
**Then** no dead links render — nav entries appear only as their stories land

**Given** an API error
**When** one arrives
**Then** the envelope's Arabic plain-language message renders — never a raw code or stack trace

### Story 2.3: Book/Edition Editor — RTL Forms, Stock States & Publish

As a **staff member**,
I want **to edit a book in Arabic-first RTL forms with autocomplete-first pickers and honest stock states**,
So that **catalog work takes minutes, not ceremony, and the public page never lies**.

**Acceptance Criteria:**

**Given** the editor form (react-hook-form wrapping React Aria fields)
**When** an Arabic field takes focus
**Then** it defaults RTL; French/Latin catalog fields carry `dir="ltr"` on their own element, never truncated mid-word

**Given** the author / category / relation pickers
**When** an existing entity is selected
**Then** no create-entity dialog opens — autocomplete-first (FR-11); creating a brand-new entity is a deliberate, separate affordance never required mid-selection

**Given** the stock control
**When** a state is set (available / out of stock / out of print)
**Then** the public page reflects it on next load within the rebuild window, and an out-of-print page shows its successor link when one exists (FR-12)

**Given** the publish action
**When** a draft is published
**Then** the event writes `change_log` (actor + `edition_published`) and triggers the debounced rebuild; unpublish returns the book to draft, reversibly

**Given** any editor mutation
**When** committed
**Then** attribution and audit rows exist per the 2.1 spine

**Given** a failed save
**When** validation errors render
**Then** every field is preserved, errors appear beneath their fields in Arabic per the UX form rules, and submit is re-enabled (never stuck disabled)

### Story 2.4: Clone-to-New-Edition

As a **staff member (a new edition just arrived from the printer)**,
I want **to clone the previous edition into a new draft carrying everything that stays true**,
So that **a new edition is live in minutes — nothing orphaned, nothing wrongly inherited**.

**Acceptance Criteria:**

**Given** a published book
**When** «نسخة جديدة» (clone) is invoked
**Then** a draft edition is created carrying authors, category, dimensions, and relation context for editing — zero orphan fields (FR-9)

**Given** the fresh clone
**When** inspected
**Then** its stock state is neutral («غير محدّث») — never the old edition's availability

**Given** publication of the clone
**When** it commits
**Then** the relation graph is recomputed: the new edition inherits the predecessor and the old edition is marked superseded — never the reverse — and the acyclic rule holds (Story 1.2's enforcement)

**Given** the old edition's public page
**When** the rebuild completes
**Then** it shows the non-current badge and the one-tap successor link (composing Story 1.6's behavior)

**Given** the clone flow
**When** run end-to-end with 2.5's capture and ingest
**Then** the combined path meets SC-3's < 5-minute bar, timed per NFR-12's protocol in Story 2.5

### Story 2.5: Scanner Bridge Ingest UI & Jacket-Pair Capture

As a **staff member**,
I want **to shoot the front and back covers on the office phone and drop the summary scan into the Scanner Bridge — with the watermark applied before my eyes**,
So that **ingest is one gesture, the moat is sealed with zero manual steps, and I can see the watermark before publishing**.

**Acceptance Criteria:**

**Given** the admin open in the office phone's browser
**When** the jacket-pair capture is used
**Then** front and back covers shoot one screen each (point, confirm, done — like adding a photo to a chat) and upload through the Epic-1 ingest pipeline

**Given** the Scanner Bridge drop-zone
**When** a summary scan is dropped
**Then** the job enters `ingest_jobs`, progress shows «جارٍ المعالجة…», and completion shows the **watermarked preview** — the watermark is visible before publish (FR-10)

**Given** a rejected upload (oversize, wrong type, or corrupt)
**When** it fails
**Then** the Arabic error states cause and next step («الملف أكبر من 15 ميغابايت. صوّره من جديد أو اختر ملفًا أصغر.»); the staff member's work is preserved and no stack trace appears (NFR-10)

**Given** the ingest jobs surface in the admin
**When** jobs run
**Then** status and retry state are visible per job, restart-safe per Story 1.3

**Given** the full new-edition journey (clone → capture → ingest → review → publish)
**When** timed per NFR-12's protocol — each staff member, 3 editions
**Then** every trial completes in < 5 minutes with zero developer steps (SC-3; evidence recorded for R1 sign-off)

### Story 2.6: Account Management via the Manager Flag

As a **flagged manager (the boss or the uncle)**,
I want **to add helper accounts, deactivate them, and re-issue authenticator QRs when phones are lost**,
So that **delegation is explicit and every account action is on the record — with no permission machinery anywhere**.

**Acceptance Criteria:**

**Given** an account holding `can_manage_users` (the boss and the uncle per FR-13)
**When** the user-management screen opens
**Then** accounts can be created (name + enrollment QR rendered at creation) and deactivated

**Given** a non-flagged staff account
**When** the user-management route is attempted
**Then** it is unavailable — the flag is the only gate; an automated UI-absence test verifies no roles/permissions UI exists anywhere in the product

**Given** a staff member's lost phone
**When** a manager re-issues the enrollment QR for that account
**Then** the old secret is invalidated (the old 6-digit code no longer verifies) and the action is logged (`user_created` / `user_deactivated` / `totp_re_issued` with the acting manager as actor)

**Given** any account-management mutation
**When** committed
**Then** `change_log.actor` records the acting manager (FR-13's attribution on account actions)

**Given** helper accounts created later (e.g., new back-office help)
**When** they sign in
**Then** they hold identical working permissions minus the flag — the named roster scales exactly as FR-13 specifies

### Story 2.7: Self-Serve Recovery — Magic Link & SSH Fallback

As a **the owner (or a staff member who lost a phone)**,
I want **every lockout recoverable without a developer — the owner via email or one command, staff via a manager's QR**,
So that **access never depends on anyone outside the shop**.

**Acceptance Criteria:**

**Given** a locked-out owner
**When** he requests recovery from the login screen
**Then** a single-use, short-lived magic link is emailed and signing in through it restores access — no developer involved

**Given** the SSH fallback
**When** the documented one-command script in `deploy/scripts/` is run on the server per the bilingual runbook
**Then** the owner's credential is reset — script and documentation live in the repo (the PRD's documented one-command fallback)

**Given** SMTP configuration
**When** set via pydantic-settings (`.env`)
**Then** the email service sends through the shop's existing mailbox with retry via the jobs table — the same service Epic 5's parrot email leg reuses, built once here

**Given** a locked-out staff member (attempt lock or lost phone)
**When** the lockout message displays
**Then** it states the self-serve path in Arabic: ask a manager to re-issue the QR (Story 2.6) — no email dependency, no developer vocabulary

**Given** all recovery paths
**When** exercised in acceptance tests
**Then** each completes owner-run: magic link, SSH script, and manager QR re-issue — SC-4's zero-developer bar holds

<!-- Epic 2 stories complete -->

## Epic 3: The Seamless Inheritance — Legacy Migration & SEO Preservation

The owner moves the legacy Django catalog into the new system without losing a record, a media asset, or a Google ranking: the import remaps books-as-unique-editions with 100% record-count reconciliation and a dry-run report that lists every skipped row; every cover and summary migrates through the watermarking ingest pipeline; a validated single-hop 301 map covers every legacy book URL; and the cutover runbook is scripted, checklisted, and rehearsed end-to-end before the live execution in Epic 4.

### Story 3.1: Legacy Data Import Pipeline

As a **the owner (J-9, migration cutover)**,
I want **the legacy SQL dump remapped into the new books-as-editions schema with a dry-run report that hides nothing**,
So that **I can prove nothing was lost before anything goes live**.

**Acceptance Criteria:**

**Given** the legacy Django 2.0 SQL dump
**When** the import pipeline runs in dry-run mode
**Then** it remaps books as unique editions, authors (M2M), categories, dimensions, and stock states into the Story-1.2 schema without writing production tables, and the run is one-shot and re-runnable (FR-14)

**Given** the dry-run report
**When** a row cannot be remapped
**Then** it appears in the report with a reason — nothing is silently dropped; an empty skip-list is an explicit, visible result

**Given** the import's reconciliation step
**When** it completes
**Then** record counts reconcile 100% for active books, authors, and categories between the legacy dump and the new database (SC-6's evidence), and a field-level spot check passes on 50 sampled books (title, author relations, category, stock state, price)

**Given** mixed Arabic/French legacy titles and free-text attribution
**When** remapped
**Then** titles survive intact (no mid-word truncation) and attribution kinds are normalized into the `published-by` / `distributed-for` / `co-published` model from Story 1.4

### Story 3.2: Legacy Media Migration

As a **the owner**,
I want **every legacy cover and summary to migrate as a watermarked, hash-versioned asset — through the same pipeline staff uploads use**,
So that **the moat is protected from the first migrated byte and no asset silently disappears**.

**Acceptance Criteria:**

**Given** the imported book records
**When** media migration runs
**Then** front cover, back cover, and summary PDF per book flow through the Epic-1 ingest pipeline (validate → Pillow → pikepdf watermark → Ghostscript downsample → hash-versioned store) — the same path as Scanner Bridge uploads, no parallel route (FR-15, DR-1)

**Given** a book whose source media is missing
**When** the migration reaches it
**Then** the asset is reported in the dry-run report — never silently dropped — and the book page renders with a fixed-aspect placeholder cover (no layout hole)

**Given** the migrated library
**When** the NFR-8 checks run
**Then** 100% of migrated summary scans carry the watermark (per-ingest check + the Story-1.3 audit job over the full set once), and served summaries meet the ≤ 5 MB median

**Given** the reconciliation
**When** it completes
**Then** every migrated book has all source-present assets as jacket pairs + summaries, and the media count reconciles against the legacy media table (SC-5/SC-6 evidence)

### Story 3.3: 301 Redirect Map & Canonical Validation

As a **a returning visitor from a years-old Google link**,
I want **every legacy book URL to land me on the right new page in a single hop**,
So that **the link still works and the rankings it carries survive**.

**Acceptance Criteria:**

**Given** the imported catalog and the legacy URL list
**When** `redirects_map.py` generates the map
**Then** every legacy book URL maps to exactly one canonical new URL (`/books/{slug}`) — single hop by construction

**Given** the redirect engine
**When** a legacy URL is requested
**Then** it returns a single-hop 301 to the new URL; the map is served by the app/Caddy configuration checked into `deploy/`

**Given** the full legacy URL list
**When** the validation crawl runs
**Then** 0 × 404, 0 × 410, and 0 redirect chains — every legacy URL resolves in one hop (FR-16's acceptance)

**Given** the new pages
**When** canonicals are inspected
**Then** each book and author page carries exactly one canonical URL, with the sitemap and structured data agreeing with it (composing Story 1.5/1.8 surfaces)

### Story 3.4: Cutover Runbook — Scripted & Rehearsed

As a **the owner (the night of the flip)**,
I want **the cutover as a checklisted, re-runnable script — rehearsed against a copy of the dump before the real flip**,
So that **launch night is a procedure, not an adventure**.

**Acceptance Criteria:**

**Given** `deploy/scripts/cutover.sh` and its checklist
**When** read
**Then** the runbook covers the architecture's sequence: Search Console baseline capture (pre-flip, on the legacy site) → admin freeze → final legacy import → 301 map activation → DNS flip → post-cutover crawl validation — each step checklisted and individually re-runnable

**Given** a copy of the legacy dump in the dev environment
**When** the rehearsal runs
**Then** final import + 301 activation + post-cutover crawl all execute cleanly end-to-end (the flip itself is Epic 4's live story; its machinery is proven here)

**Given** a failed step mid-runbook
**When** it occurs
**Then** the runbook halts at the failed checklist item with its state visible — never continues silently, and the admin freeze releases cleanly

**Given** the rehearsal output
**When** R1 sign-off reviews it
**Then** the reconciliation counts (3.1), media report (3.2), and 301 crawl (3.3) are attached as launch evidence for the Epic 4 gate

<!-- Epic 3 stories complete -->

## Epic 4: The Zero-Nephew Launch — Production Platform & Owner-Run Operations

The shop goes live on a single droplet the owner controls without a developer: one-command deploy and restore, daily backups with a weekly automated restore test and admin-visible status, self-hosted dashboards plus a free external uptime probe, blocking performance gates proven under load — and the cutover executed per the rehearsed runbook with Google rankings preserved. No new FRs: this epic executes FR-14..16's live cutover and owns the operational NFRs (SC-4/NFR-13's home).

### Story 4.1: Production Deployment Platform

As a **the owner**,
I want **a fresh VPS turned into the serving site by one documented command — and redeployment to stay one command forever**,
So that **the shop's server is mine to run, not a developer's to visit**.

**Acceptance Criteria:**

**Given** a fresh 1 GB DigitalOcean droplet on a Debian 13 host (owner decision C, provisioned by the playbook from the DO API token)
**When** the Ansible playbook runs (`provision → harden → docker → stack → seed-restore`)
**Then** SSH is hardened, the firewall is up, and the full Compose stack serves the site: app + Caddy 2.11 + builder + VictoriaMetrics + VictoriaLogs + Grafana + ntfy, with SQLite, media, and telemetry as volumes

**Given** the DO API token the playbook consumes (guardrails, owner request 2026-11-23)
**When** the playbook runs
**Then** it acts create-only: the token contract is `droplet:create` + `droplet:read` + `ssh_key:read` + `firewall:read` (read-only, required by the community.digitalocean droplet module) — no delete/update scopes exist, so no existing droplet (including the legacy 9-year one) can ever be removed by automation; a droplet named `dalfk-ng` already existing aborts the run with a clear message instead of touching it; the created droplet is tagged `dalfk-ng` and only tagged resources are referenced; the token is revoked by the owner after cutover

**Given** the ntfy service in the Compose stack
**When** provisioned by the Ansible role
**Then** its auth configuration (user/token database backing the orders-topic ACL) is provisioned, and Caddy exposes the ntfy endpoints only as required for authenticated device subscribe/publish — Story 5.3's protected topic has its enforcement home here (DR-3's perimeter holds on the notification plane)

**Given** the droplet's 1 GB memory envelope (owner decision C, 2026-11-23 — budget-first sizing on a Debian 13 host, with Story 4.5 as the measuring instrument and a pre-authorized 2 GB bump at the flip gate)
**When** the Compose stack is inspected
**Then** per-service `mem_limit`s are set (the app's limit sized above the ingest spike), a ≥ 4 GB swap file is provisioned by the Ansible role and is load-bearing at this envelope, and the builder runs under a tightened Node heap cap (`--max-old-space-size`); the builder defers while ingest jobs are processing, and the documented fallback is the pre-authorized vertical bump to 2 GB at the Story-4.6 flip gate if measurement demands

**Given** Caddy in front
**When** the site is served
**Then** Caddy's `file_server` is the server of record for web-static and media — the NFR-4 concurrency decision, consistent with Story 1.5 — with TLS issued and auto-renewed (NFR-9 by configuration), security headers + CSP set once at the proxy for all responses (CI-asserted since Story 1.1), media long-cache versioned URLs, HTML short-TTL/ETag, and `/api` + `/admin` carrying `X-Robots-Tag: noindex`; FastAPI serves the API and the admin SPA only

**Given** a merge to `main` passing all gates
**When** CI completes
**Then** the multi-stage image is pushed to GHCR and Ansible deploys it with `alembic upgrade head`, the builder runs the first full prerender on-droplet against the live DB, and `deploy.sh` remains the documented manual wrapper for the same flow

**Given** the Ansible fresh-VPS + seed-restore path
**When** exercised
**Then** it doubles as staging validation and the disaster-recovery rehearsal (the architecture's zero-cost, one-production-environment posture)

**Given** the shop's secret material
**When** the deployment is inspected
**Then** secrets live only in the droplet's `.env` / rclone config — never in the repo

### Story 4.2: Self-Hosted Observability Plane

As a **the owner**,
I want **the shop's health visible on my own dashboards — with alerts that reach my pocket through the same channel orders will use**,
So that **I know about problems before customers do, with zero SaaS bills**.

**Acceptance Criteria:**

**Given** the FastAPI app
**When** it runs
**Then** OpenTelemetry instrumentation exports OTLP to VictoriaMetrics (metrics) + VictoriaLogs (logs) on the same VPS, and every request log carries a correlation ID, route, latency, and error stack when applicable

**Given** Grafana OSS
**When** provisioned from `deploy/grafana/`
**Then** system-health dashboards exist for request rate, error rate, latency p95, and ingest-job health, with alert rules (error-rate, latency, backup failures) notifying through **ntfy + email** — one notification subsystem, several uses

**Given** an error above warning severity
**When** it occurs
**Then** it is never silent: it appears in VictoriaLogs with severity filtering and, per rules, in an alert

**Given** the admin's Arabic-RTL stats surface
**When** opened
**Then** it reads the shop's own `analytics_events` / `change_log` tables (server-side, no third-party trackers) and is ready to surface product usage as those events begin in later epics — DR-3's privacy regime honored

### Story 4.3: Backups, One-Command Restore & Weekly Verification

As a **the owner**,
I want **the whole business backed up daily, off-site, and proven restorable — with the status visible on my admin**,
So that **one server is a choice, not a gamble**.

**Acceptance Criteria:**

**Given** the live SQLite database
**When** the daily backup runs (host cron)
**Then** it uses SQLite's online-backup mechanism — never a raw copy of a live WAL file — alongside the media library, rotated locally per the documented window

**Given** the local backups
**When** the rclone sync runs
**Then** copies land in the shop's own OneDrive on their own documented retention window, aligned with DR-3's deletion-propagation duty (backups are never queried directly as customer records)

**Given** the weekly automated restore test
**When** it runs
**Then** a restore from the latest local backup is exercised automatically: record counts reconcile and 5 random summary PDFs open readable — the result is recorded (NFR-7's verification)

**Given** the admin
**When** the owner opens the backup status screen
**Then** last-backup time, next scheduled run, last restore-test result, and any failures are visible in Arabic without developer vocabulary

**Given** a disaster
**When** `restore.sh` runs per the bilingual runbook
**Then** the database and media restore in one documented owner-runnable command (SC-4/NFR-13)

### Story 4.4: Uptime Probe — External + On-Box

As a **the owner**,
I want **an uptime watch that lives outside the server it watches**,
So that **a dead droplet can't tell me everything is fine**.

**Acceptance Criteria:**

**Given** the free external prober (UptimeRobot-class)
**When** configured on the public URL at a 5-minute interval
**Then** outages alert through email + ntfy, and the probe's own status page/URL is documented in the runbook

**Given** the on-box Grafana health checks
**When** an app-level fault occurs (error-rate spike, latency, backup failure)
**Then** they alert through ntfy as defense in depth — the external plane catches droplet/network outages, the on-box plane catches application faults (NFR-6's two planes)

**Given** a month in production
**When** uptime is measured
**Then** the external monitor's monthly report evidences NFR-6's ≥ 99.5% target

**Given** the standing production-check cadences the NFRs name (NFR-1 weekly production Lighthouse, NFR-9 post-renewal TLS scan, the pdf.js pin-review tickler)
**When** the host-level cron runs beside the backup scripts
**Then** the weekly production Lighthouse capture reports on home/catalog/top book pages, a TLS-grade scan fires on Caddy's certificate-renewal event, and the pin-review tickler re-evaluates the pdf.js 2.16.x pin against the NFR-15 device floor — Story 4.6's launch checklist records all three as standing cadences, not one-time checks

### Story 4.5: Pre-Launch Load Tests

As a **a visitor on launch day (spike traffic)**,
I want **the single-server shape proven at load before the flip**,
So that **relaunch day doesn't become outage day**.

**Acceptance Criteria:**

**Given** the production-shaped stack (Compose, full migrated-scale catalog)
**When** the load test drives 100 concurrent users at prerendered pages
**Then** p95 server response ≤ 200 ms (NFR-4) — cache-first serving holds under the spike, results documented

**Given** the same load against `/api/search` on the full catalog
**When** measured
**Then** p95 ≤ 1 s (NFR-5) — composing Story 1.9's measurement into launch evidence

**Given** a media-processing spike during load
**When** ingest jobs run concurrently with traffic
**Then** page serving stays within budget (CPU-bound media work stays off the request path per the architecture)

**Given** the dangerous coincidence — a full Node rebuild triggered during a large-summary ingest
**When** both run concurrently on the 1 GB droplet (owner decision C, 2026-11-23; swap made load-bearing)
**Then** no OOM kills occur and page serving stays within budget — Story 4.1's memory controls (per-service mem_limits, the swap file, the builder heap cap, the builder-defers-while-ingesting rule) hold under exactly this scenario; if it cannot hold at 1 GB, the pre-authorized 2 GB bump at the flip gate fires

**Given** the results
**When** recorded
**Then** they attach to the launch checklist (Story 4.6) as pass/fail gates, not informational notes

### Story 4.6: Launch — Execute the Cutover & Verify

As a **the owner (launch night) and every visitor arriving from an old Google link**,
I want **the rehearsed cutover executed live and the aftermath verified**,
So that **the shop wakes up on its new site with rankings, content, and dignity intact**.

**Acceptance Criteria:**

**Given** Epics 1–3 complete, the ops plane green (4.1–4.5), and the CSP-hydration verification green (Story 1.12 probe re-run + Story 1.13 compose-smoke through the production-shaped stack) — **flip gate added 2026-11-23, sprint change proposal**
**When** launch night arrives
**Then** the rehearsed runbook executes live in order: Search Console baseline captured on the legacy site → admin freeze → final legacy import → 301 map activation → DNS flip → post-cutover crawl

**Given** the two unused GoDaddy CNAMEs (`gestion`, `logs` — legacy-box services the owner confirmed unused on 2026-11-23)
**When** the DNS flip edits the apex A record
**Then** no runbook step depends on them; they resolve to the new droplet and break harmlessly (nothing consumes them), and deleting the two records is the owner's optional post-launch tidy-up

**Given** the post-cutover crawl
**When** it completes
**Then** every legacy book URL returns a single-hop 301 with 0 × 404/410 (FR-16's live completion; SC-6 sign-off with the reconciliation counts attached)

**Given** the new site at launch
**When** verification runs
**Then** the no-JS crawl of the 100 most-visited URLs passes, production Lighthouse ≥ 90 holds on home/catalog/top book pages, the external TLS scan grades A, and the standing cadences from Story 4.4 (weekly production Lighthouse, post-renewal TLS scan, pdf.js pin-review) are recorded on the launch checklist

**Given** the first month after relaunch
**When** staff publish real editions
**Then** NFR-12's timing is re-verified on 3 real editions (SC-3's month-1 clause), and the owner's help-request count for routine ops reads zero (SC-4)

**Given** Search Console
**When** monitored monthly against the captured baseline
**Then** impressions/clicks are tracked toward parity within 3 months (SC-2's measurement begins here — evidence for the R1→R2 decision gate)

**Given** Search Console image-query data for the 4–6 weeks after cutover
**When** the owner reviews legacy `/media/*` traffic
**Then** the accept-the-loss decision (owner, 2026-11-23) is revisited only if the image-query collapse is material — legacy media remains in `legacy_backup/` so a media URL map can still be built later without re-import

<!-- Epic 4 stories complete -->

## Epic 5: Orders Without Ceremony — Release 2

Gated by the R1 decision gate (catalog relaunched, rankings intact, team confident) and the owner's completed CNDP prior declaration: a customer gathers books into an account-free cart that survives reloads and computes totals from fixed prices, then checks out in one screen or sends the order as a prefilled WhatsApp message; every order — web automatic, WhatsApp and phone staff-entered in ≤ 30 seconds — lands in one Order Ledger that sounds on the tablet, pushes through self-hosted ntfy, and emails within 60 seconds; the shop closes each order with three taps of truth, recognizes returning customers by phone number, prints packing slips carrying the computed total, and serves Gulf buyers the welcome mat. Customer data stays minimal — deletable in one action, anonymized after 24 months, with deletion propagating to backups.

### Story 5.1: Order Ledger Core & the 30-Second Quick-Add Row

As a **staff member (a phone order just ended)**,
I want **to log the order in one row without leaving the Ledger**,
So that **every order that arrives on any channel exists in one list — in under 30 seconds**.

**Acceptance Criteria:**

**Given** the Alembic migration for this story
**When** it runs
**Then** `orders` exists storing only name, phone, city, note, line items, source (web/whatsapp/phone), state, timestamps, and the server-computed total in integer centimes — no payment data field exists anywhere (NFR-17's inventory)

**Given** the Order Ledger page
**When** a staff member opens it
**Then** the OrderQuickAddRow is the first focusable element: title field with search-as-you-type over existing books (free text accepted — the book can be attached later without losing the order), quantity, price, phone, city, note, and a large «أضف» button — every field visibly labeled in Arabic, never placeholder-only

**Given** the quick-add row
**When** a WhatsApp/phone order is entered
**Then** the order is created with the correct source tag in ≤ 30 seconds of staff effort (FR-19's budget, timed in acceptance)

**Given** a duplicate order for the same phone within a short window
**When** «أضف» is tapped
**Then** the row prompts «هل هذا الطلب موجود؟» before creating a second one

**Given** the ledger list
**When** orders from all three sources exist
**Then** each shows source, timestamps, and customer phone; the empty state («لا توجد طلبات اليوم») renders with the quick-add row still ready

### Story 5.2: The Order Card — Three Taps of Truth

As a **staff member**,
I want **to advance an order with one tap per state and have nothing depend on memory**,
So that **the shop closes every order the same working day and no order hides**.

**Acceptance Criteria:**

**Given** an order in the Ledger
**When** its card renders
**Then** the state row shows the shop's own words in operational order — جديد / تم التواصل / تم التجهيز / تم — as a radiogroup of buttons with `aria-pressed`, ≥ 56px targets

**Given** any state button
**When** tapped
**Then** the transition commits in one tap with a timestamp — **no confirmation dialog**; a mis-tap is corrected by tapping the next state (FR-20)

**Given** cancellation
**When** chosen
**Then** it requires a reason, is recorded distinctly from done, and the change log notes it (stock state consequences flow per the record)

**Given** an order uncontacted for more than 4 working hours
**When** the Ledger renders
**Then** the order flags itself visually and the flag is announced to screen readers — working hours read from config (Africa/Casablanca + shop hours), never hardcoded

**Given** the Ledger
**When** it refreshes
**Then** the 30-second poll updates rows in place — never flashing a loading state over existing rows

### Story 5.3: The Parrot — Three Channels in 60 Seconds

As a **staff member (my hands are full)**,
I want **every new order to announce itself three ways — sound, push, and email**,
So that **no order waits unseen, even if I missed the sound**.

**Acceptance Criteria:**

**Given** an order created on any source (web automatic or staff quick-add)
**When** it commits
**Then** the parrot fires server-side: a push to the self-hosted **ntfy** orders topic and an email through the Story-2.7 SMTP service via the jobs table with retry — independent of any open tab

**Given** the ntfy orders topic
**When** its access control and payload are inspected
**Then** it is ACL-protected per DR-3: staff subscribe with per-device access tokens issued at enrollment, unauthenticated subscribe/publish attempts are rejected (403), and the push payload is minimized — order id plus a plain Arabic «طلب جديد»; customer details are read from the Ledger, never broadcast

**Given** 10 consecutive test orders
**When** measured
**Then** all three channels deliver within 60 seconds of order creation against the ACL-protected topic (NFR-11's protocol, per release)

**Given** the ntfy topic
**When** other alert rules fire (Grafana, uptime)
**Then** they ride the same topic — one notification subsystem, several uses

### Story 5.4: The Cart Without an Account

As a **a visitor (Haj Larbi building a restock list)**,
I want **a light cart tray that survives reloads and never asks me to sign up**,
So that **I can gather the code and its commentary before checking out**.

**Acceptance Criteria:**

**Given** any BookCard or the book page's ThumbBar
**When** «اطلبه الآن» / add is tapped
**Then** the book joins the cart (Zustand persist → localStorage, versioned schema with migrations, capped ~100 line items) and the count badge updates via `aria-live` — **no sign-up step exists anywhere in the flow**

**Given** the CartSheet
**When** opened from the header badge
**Then** it docks as a bottom drawer (~85% height): line items with cover thumb, quantity stepper, line total, remove («احذف [عنوان الكتاب]»), running total announced politely, «إتمام الطلب» primary + «متابعة التصفّح» secondary

**Given** a page reload
**When** the visitor returns
**Then** the cart and its count survive (FR-17); the store hydrates **after** first paint — the prerendered page is complete without it (NFR-16 preserved)

**Given** a 2016-era Android reference device
**When** the cart is used
**Then** add, adjust, and remove all work smoothly, and every change recomputes the total from fixed per-book prices

**Given** an empty cart
**When** opened
**Then** «سلّتك فارغة» + «تصفّح الإصدارات» — never a disabled checkout button

**Given** desktop
**When** the sheet opens
**Then** it docks as a side sheet (inline-end) per the UX breakpoints, with the dialog pattern intact

### Story 5.5: One-Screen Checkout — Web Form or Prefilled WhatsApp

As a **a customer ready to order**,
I want **one screen — name, phone, city, note — or a prefilled WhatsApp message**,
So that **placing the order takes less effort than a phone call, with a human confirming after**.

**Acceptance Criteria:**

**Given** the checkout screen
**When** it renders
**Then** the cart summary and computed total sit above the four fields (React Aria fields per the UX form rules: visible labels, validate on blur, the phone's live format hint «06X XX XX XX», fields never cleared on error, submit never disabled, busy state «جارٍ الإرسال…»)

**Given** the honeypot field and rate limits
**When** a bot submits
**Then** it is silently discarded / throttled (10 orders/min/IP) — no CAPTCHA anywhere

**Given** a submitted web order
**When** `POST /api/orders` receives it
**Then** the server re-validates every book ID and **computes the total from fixed prices** — the client's displayed total is guidance, never trusted; the ledger entry is created automatically with `source=web` carrying the computed total (FR-18)

**Given** an invalid phone (non-Moroccan, non-GCC format)
**When** validation runs
**Then** it fails with a specific Arabic message beneath the field — a wrong number means a lost order, so this is the one field watched live

**Given** a successful submission
**When** the confirmation renders
**Then** it states the DR-4 promise explicitly and atomically — «طلبك أُرسل. سنتصل بك اليوم على الرقم …» — never implying payment or instant fulfillment, and it is announced `aria-atomic` as one complete promise

**Given** the WhatsApp option
**When** chosen
**Then** `wa.me` opens with a prefilled message carrying the cart and its computed total — the order lands via the staff-entered path (source=WhatsApp)

**Given** the R2 launch checklist
**When** checkout ships to production
**Then** the **CNDP prior declaration is confirmed complete on the checklist before the flip** — the point personal-data collection begins (DR-3's formality as a hard gate, not an assumption)

### Story 5.6: Tap-to-Act & the Returning Customer

As a **staff member calling the customer back**,
I want **their number one tap away and their history one glance away**,
So that **the human close is fast and personal — without any account machinery**.

**Acceptance Criteria:**

**Given** an Order Card
**When** the customer's number is tapped
**Then** it initiates a call (`tel:`) or opens WhatsApp (`wa.me`) with the number preloaded — both intents verified on the shop's Android tablet (FR-22)

**Given** an order from a previously seen phone number
**When** its card renders
**Then** that customer's prior orders display (FR-23) — recognition by number alone, with no account-creation prompt anywhere in the product

**Given** the phone link
**When** inspected
**Then** it is a real link that dials on any device, announced accessibly as the action it performs

### Story 5.7: The Packing Slip

As a **the order preparer**,
I want **a printed slip per order carrying what I need at the shelf**,
So that **preparation doesn't depend on the tablet being free**.

**Acceptance Criteria:**

**Given** an order in any state
**When** «طباعة وصل الإرسال» is tapped
**Then** the print stylesheet renders the slip: line items with quantities, the customer's city and note, **the computed total as preparer guidance**, and the shop's contact details — page chrome dropped

**Given** a mixed-quantity order (multiple titles, varying quantities)
**When** printed on the shop's printer
**Then** the slip is correct and legible — verified on the shop's actual printer (FR-24)

### Story 5.8: The Gulf Welcome Mat

As a **a Gulf buyer (GCC states)**,
I want **the site to finally tell me how to order from abroad**,
So that **I can start the conversation I'm already used to having by phone**.

**Acceptance Criteria:**

**Given** the Gulf page (`pages` route)
**When** visited
**Then** it explains ordering from the GCC: WhatsApp/email contact, per-order shipping quote, bank transfer — with the DR-4 request framing and its OG card rendering cleanly in chat

**Given** a contact tap on the page (WhatsApp or email)
**When** it occurs
**Then** a `contact_tap` event lands in `analytics_events` and the count is visible in the admin stats surface (FR-25; SC-12's measurement begins — non-zero within 3 months of shipping is the PRD's target)

**Given** the page
**When** loaded on weak 3G
**Then** it holds the same performance and a11y gates as every public route

### Story 5.9: Customer Data Lifecycle — Minimal, Deletable, Anonymized

As a **the owner (a customer asked to be forgotten / the law requires the schedule)**,
I want **customer data kept to the minimum, deletable in one action, and reduced to anonymous statistics on schedule**,
So that **the shop honors Law 09-08 without ceremony — and the sales history survives the identity**.

**Acceptance Criteria:**

**Given** a customer's deletion request
**When** a staff member performs the one-action deletion from the Order Card
**Then** the personal identifiers (name, phone, city, note) are removed from the live database immediately — verified by database inspection (NFR-17's test)

**Given** the rotating backups (local + OneDrive)
**When** copies age past their documented retention windows
**Then** the deletion propagates as each ages out — backups are never queried directly as customer records (DR-3)

**Given** completed orders older than 24 months
**When** the APScheduler anonymization job runs
**Then** their personal identifiers are automatically reduced to anonymized order statistics — the record survives as sales history, the identity does not

**Given** an access or rectification request
**When** a staff member handles it
**Then** the same one-action staff path serves it — copy or correction, no developer involved

**Given** the runbook
**When** read
**Then** the retention schedule, deletion procedure, and backup-propagation behavior are documented in plain language (bilingual, Arabic-first)

### Story 5.10: R2 Release Gates — Accessibility & Device Hardening

As a **visitor on a cracked 2016-era Android — including screen-reader users at the moment of checkout — and the staff working the Ledger**,
I want **checkout and the Ledger held to the same blocking accessibility and device gates as the R1 catalog**,
So that **dignity holds at the moment of commitment, on every device, whatever the assistive technology**.

**Acceptance Criteria:**

**Given** the R2 public routes (checkout, the Gulf welcome mat)
**When** the axe-core Playwright suite runs
**Then** zero critical violations — the automated gate extends to every new route (NFR-14)

**Given** the manual Arabic screen-reader pass (NFR-14's five-page letter — checkout and the Ledger are two of the five)
**When** VoiceOver (iOS Safari) and TalkBack (Android Chrome) traverse checkout and the Ledger
**Then** interactive elements announce outcome-named Arabic labels, the running total and the order confirmation are announced politely and atomically, the state row reads as a correct radiogroup, and the stale-order flag is announced, not just colored

**Given** the manual keyboard pass
**When** checkout and the Ledger are traversed without a pointer
**Then** tab order follows the RTL reading order, focus is visible and restored after the CartSheet closes, and a failed submit scrolls to and focuses the first error (UX-DR11/DR16)

**Given** the three reference devices on a throttled-3G profile
**When** the checkout flow and the Ledger are exercised end-to-end
**Then** the full journey works on the 2016-era Android, the modern Android, and the recent iPhone — evidence recorded for R2 sign-off (NFR-15)

**Given** reflow and forced-colors checks
**When** run at 320px width, 200% zoom, and Windows High Contrast
**Then** the checkout form and the Ledger hold without horizontal scroll and lose no meaning — labels and icons carry every state independently (UX-DR19)

**Given** the R2 launch checklist
**When** compiled
**Then** this story's evidence attaches beside the CNDP prior declaration and the 10-order parrot measurement — R2 does not ship without it

<!-- Epic 5 stories complete -->

## Epic 6: Demand Creation & the Moat — Release 3

Gated by R2 metrics proving the team trusts the order pipeline: returning visitors see "new since your last visit" — the full change log since their last visit, not the shelf's 30-day window — without an account; every published book generates its social post in one tap; stand QR posters and Meta ad campaigns land on tracked URLs reported per event and per campaign; after the 50-book pilot meets its exit criterion, search-inside answers page-level queries over the summary corpus and opens the watermarked PDF without raw text ever reaching the browser; and prospective authors take the Publish-With-Us path into a WhatsApp inquiry.

### Story 6.1: Restock Radar — "New Since Your Last Visit"

As a **a returning bookshop owner (Haj Larbi, two weeks later)**,
I want **to see exactly what changed since my last visit — without an account**,
So that **the shop remembers me kindly, and a long absence means a fuller list, not an empty one**.

**Acceptance Criteria:**

**Given** an anonymous visitor with a stored last-visit timestamp (no PII)
**When** they return
**Then** the Restock Radar surfaces only post-last-visit changes — new editions and restocks from the **full change log**, not the FR-32 shelf's 30-day window (FR-26)

**Given** a visitor absent for months
**When** they return
**Then** everything missed in the whole window appears — a long absence surfaces the full backlog, never "nothing new"

**Given** a first-time visitor
**When** they arrive
**Then** no personalization renders — the radar only ever speaks to a known last visit (anonymous, account-free)

**Given** a return visit with no changes since
**When** the radar renders
**Then** an honest empty state appears with the browse CTA — never a blank area

### Story 6.2: The Social Flywheel — One-Tap Post

As a **staff member (the book just went live)**,
I want **the social post generated in one tap from the published book**,
So that **marketing never waits for the catalog and the catalog never goes stale**.

**Acceptance Criteria:**

**Given** a published book
**When** «أنشئ منشورًا» is tapped in the admin
**Then** the post renders per-channel — Facebook/Instagram format with the cover image, Arabic copy, and the book's link — ready for manual publishing (the free posture: rendered output, no API integration)

**Given** the flywheel
**When** used on each new book
**Then** ≥ 1 post per new book with ≤ 1 minute of staff effort and zero developer steps (FR-27; SC-11's per-book cadence)

**Given** the post generation
**When** it completes
**Then** the event is logged (change_log/analytics_events) so posting cadence is measurable

### Story 6.3: Stand QR Posters with Per-Event Tracking

As a **staff member prepping a book-fair stand**,
I want **printable QR posters that land scanners on the book and count per event**,
So that **physical presence becomes a measurable source of orders**.

**Acceptance Criteria:**

**Given** a book and an event label
**When** the QR poster is generated (server-side `qrcode`)
**Then** a printable poster page renders with the QR landing on the book page via a tagged URL

**Given** a scanned poster
**When** the tagged URL opens
**Then** the visitor lands on the correct book page and a `qr_scan` event with the event label lands in `analytics_events` — parsed server-side from URL parameters, no third-party tracker

**Given** the admin stats surface
**When** multiple events exist
**Then** per-event scan counts report separately (FR-28; J-10's counted arrivals)

### Story 6.4: Campaign-Tagged Shelf URLs

As a **the owner running a Meta ad**,
I want **campaign landings on the what's-new shelf, counted per campaign**,
So that **ad spend is measurable without third-party trackers**.

**Acceptance Criteria:**

**Given** a distinct campaign URL (tagged what's-new shelf link)
**When** a visitor lands from the ad
**Then** a `campaign_landing` event with the campaign tag lands in `analytics_events`, parsed server-side from URL parameters

**Given** the admin stats surface
**When** campaigns report
**Then** each campaign's landings appear separately (FR-31; SC-11's per-campaign reporting)

**Given** the campaign landing page
**When** loaded
**Then** it is the ordinary prerendered shelf — the same performance, a11y, and no-JS guarantees, with the tag as the only difference

### Story 6.5: Search-Inside the Corpus — Pilot & Launch

As a **a practitioner (J-8, daily reference use)**,
I want **page-level search over the summary corpus that opens the watermarked PDF at the right page**,
So that **the moat becomes a daily tool — without ever handing anyone the raw text**.

**Acceptance Criteria:**

**Given** the 50-book pilot corpus
**When** OCR runs
**Then** it builds a **page-anchored internal FTS index** — raw OCR text is stored server-side only and is never serialized to clients (verified by network inspection of search responses: no raw text in any payload)

**Given** the fixed 20-query Arabic test set over the pilot corpus
**When** the pilot's exit criterion is measured
**Then** the expected page hit appears in top-3 results for **≥ 80% of queries** — the launch gate; below the bar, the feature stays internal and the index improves instead

**Given** a passing pilot and launch
**When** a visitor searches inside
**Then** page-level hits render and opening one launches the SummaryReader **at the right page** (page-anchored deep links composing Story 1.7)

**Given** any search-inside interaction
**When** audited
**Then** the watermarked PDF remains the only public artifact (DR-1) — raw text, unwatermarked content, and downloadable corpora do not exist anywhere

**Given** search-inside usage
**When** measured
**Then** events land in `analytics_events` and the admin stats surface reports usage growth (SC-11)

### Story 6.6: The Publish-With-Us Path

As a **a prospective author (a law professor with a manuscript)**,
I want **a dignified path into a publishing conversation**,
So that **the shop's second revenue line has a front door**.

**Acceptance Criteria:**

**Given** the Publish-With-Us page
**When** visited
**Then** the publishing-services offer renders with a WhatsApp inquiry flow — the inquiry opens WhatsApp with a prefilled message (free tap-to-chat posture)

**Given** the page
**When** its links are inspected
**Then** the flow links back to the author-page catalog of published works (the PRD's FR-30 clause — proof by example)

**Given** a contact tap
**When** it occurs
**Then** a `contact_tap` event lands in `analytics_events` and the count is visible in the admin stats surface (SC-12: non-zero within 3 months of shipping is the PRD's target)

**Given** the page
**When** loaded on weak 3G
**Then** it holds the same performance, a11y, and prerender guarantees as every public route

**R3 release sign-off (blocking, NFR-14/15):** before any R3 surface ships publicly, the new routes — Restock Radar, Publish-With-Us, campaign-tagged shelf landings, search-inside results — pass the same gates as R1/R2: axe-core zero-critical, the manual Arabic screen-reader pass (VoiceOver + TalkBack) on the new surfaces, the three-reference-device pass on a throttled-3G profile, and the reflow/forced-colors checks — evidence attached to the release checklist exactly as Stories 1.11 and 5.10 prescribe for R1/R2.

<!-- Epic 6 stories complete -->

---

## Course-Correction Decision Record (owner, 2026-11-23)

Recorded via the sprint change proposal (`sprint-change-proposal-2026-11-23.md`), after the Epic 3 dress rehearsal on real data:

1. **Slug strategy (Ledger ⑦)**: imported books keep canonical `/books/legacy-{id}` at launch — the rehearsed, live-validated 301 map stands unchanged. Readable Arabic slugs are deferred post-cutover pending Search Console data; new books may use readable slugs from the admin publish flow.
2. **Legacy `/media/*` image URLs (Ledger ⑧)**: accepted loss at cutover. Revisited only on material Search Console image-query evidence in the 4–6 weeks after launch (Story 4.6 verification); legacy media stays in `legacy_backup/` so a media URL map can be built later without re-import.
3. **CSP amendment (Ledger ①)**: `script-src 'self' 'unsafe-inline'` accepted with documented justification and compensating controls — architecture, Transport & security headers row, amended 2026-11-23. Implemented by Story 1.12; guarded by Story 1.13's compose-smoke gate.
4. **Standing lesson (Ledger E)**: validate generated artifacts (maps, CSP, URLs) against the LIVE legacy site / real stack, never against the generator's own output — three strikes of one class (Docker pair, 301 pattern, CSP) made mechanical by Story 1.13.
5. **Droplet envelope (owner, 2026-11-23 pre-Epic-4 session)**: budget-first sizing — **1 GB class on a Debian 13 host** (decision C) with the existing memory controls made load-bearing: a ≥ 4 GB Ansible-provisioned swap file, a tightened builder Node heap cap, the builder-defers-while-ingesting rule unchanged. Story 4.5's load test is the measuring instrument on the real box; the **pre-authorized fallback is a vertical bump to 2 GB at the Story-4.6 flip gate** if its measurements demand it. Stories 4.1/4.5 ACs amended accordingly; the architecture's sizing note carries a dated amendment.
6. **SMTP resolved (owner, 2026-11-23 pre-Epic-4 session)**: real delivery via the owner's **Gmail App Password** — the jobs-table pipeline is endpoint-agnostic, so cutover is five env vars, and switching to the uncle's Gmail later is the same five vars. Customer-facing email (Epic 5's parrot leg) is revisited in R2. The 4.6 "SMTP real-vs-deferred" stop point is thereby resolved early: real, personal-Gmail, customer-mail deferred.
7. **Story-4.5 load-gate verdict + NFR-5 bar corrected (owner, 2026-11-23, measured on the production box through a temporary `test.daralafak.com` rehearsal door, datacenter-vantage runner)**: the 1 GB envelope **passes** the pages gate (NFR-4: p95 112 ms ≤ 200 ms at 100 concurrent, 1,868 rps, zero errors — after three measured fixes: keep-alive load driver, build-time `.gz` precompression served via Caddy `precompressed`, and the legacy-301 map as one hash lookup instead of 2,090 linear routes) and **passes** the coincidence gate (17-page summary — the real worst case, book 863 — through the watermark pipeline overlapping a full rebuild: zero OOM kills, both completed, pages p95 133 ms). The search gate **fails at 100 concurrent on any affordable droplet**: the single vCPU is consumed by ~33 ms of per-search Python work, so capacity caps at ~26–30 rps (2 workers and the measured 2 GB bump both leave it failing; verified experimentally). **Owner verdict: stay at 1 GB**; NFR-5's launch gate is corrected to a realistic bar — **p95 ≤ 1 s at 25 concurrent searches**, which this box meets — the 100-concurrent figure was a sizing heuristic, never a measured customer need. The 60/min/IP search limiter stays on as the abuse guard, and the standing weekly production checks (Story 4.4) watch real search latency; if post-launch traffic contradicts the corrected bar, the bump decision reopens with evidence. The 2 GB pre-authorization (entry 5) is thereby **not exercised**: measurements say the memory envelope holds.
8. **Epic-5 sequencing course-correct + production box deleted pre-launch (owner, 2026-11-23, post-4.5 session)**: with 4.1–4.5 done and the production droplet deliberately deleted (budget-first — everything it held derives from `legacy_backup/` + the repo, so nothing was lost), the owner ordered **Epic 5 (R2) stories built before the flip, on the Mac dev stack** (`deploy/compose.dev.yaml`). Story 4.6 (launch night) is **deferred to an explicit owner signal** and remains **owner-supervised only — the loop never executes it autonomously**; the fix-plan queue is reordered so Epic 5's stories come first and 4.6 sits behind them (Epic 6 behind 4.6). This is dev-ahead-of-gate by explicit owner decision: the R1→R2 decision gate (catalog relaunched, rankings tracked toward parity) and the CNDP prior declaration still bind **shipping to production** — nothing from Epic 5 reaches the public site before 4.6 and its gates. At the owner-scheduled re-provision: create the fresh droplet (create-only token) → one-shot `deploy.sh` (~45–60 min, proven) → note the NEW IP → the owner's GoDaddy apex flip — and **strip the now-inert `test.daralafak.com` block from `deploy/caddy/prod.caddy`** (checklist item); admin TOTP re-scan happens on first login (by-design one-shot behavior).
