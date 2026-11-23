# Ralph Fix Plan

## Stories to Implement

### The Five-Second Answer — Public Catalog Relaunch
> Goal: A visitor arriving from Google, a WhatsApp share, or a QR poster gets the complete answer on any book page — nine fields above the fold at 360×640 on weak 3G — and can browse the paginated catalog, follow one-tap edition links into the Edition Archive, look inside the watermarked summary, visit author pages, search grouped by legal structure, share links that unfurl cleanly, and browse the dated what's-new shelf. Story 1.1 is the mandated first implementation story. The epic carries the catalog schema + change-log substrate, the watermarking ingest pipeline, the design tokens + Phase 1–2 component kit, the event-triggered builder, and the blocking performance/a11y/no-JS gates. Developed against seed content; real catalog volume arrives with Epic 3.

- [x] Story 1.1: Repository Initialization via the Starter Commands
- [x] Story 1.2: Catalog Schema, Change-Log Substrate & Seed Fixtures
- [x] Story 1.3: Watermarking Media Ingest Pipeline & Monthly Audit
- [x] Story 1.4: Design Tokens, RTL Root & the Phase 1 Component Kit
- [x] Story 1.5: Builder, Internal API & the Browsable Catalog
- [x] Story 1.6: The Book Page — the FR-2 Contract & Edition Truth
- [x] Story 1.7: Look Inside & the Inspectable Book
- [x] Story 1.8: Author Pages & the Share/SEO Surfaces
- [x] Story 1.9: Legal-Structure Search
- [x] Story 1.10: The What's-New Shelf
- [x] Story 1.11: Performance, Accessibility & No-JS Gate Hardening
- [x] Story 1.12: CSP & Hydration Repair
- [x] Story 1.13: Compose-Smoke E2E Through Real Caddy
  > > **Added 2026-11-23 — sprint change proposal.** Closes the CI-blindness class (three strikes: Docker pair, 301 pattern, CSP — each passed CI while broken behind Caddy).
  > As a **the team**
  > I want **CI to test through the real Caddy stack**
  > AC: Given `deploy/scripts/compose-smoke.sh`, When run, Then it boots the real Compose stack (Caddy + app + builder) against a seeded data volume and executes the Playwright hydration probe of Story 1.12 (search links > 0, zero CSP errors, jacket viewer, mobile menu), exiting non-zero with the console log attached on failure
  > AC: Given CI, When the workflow runs, Then a blocking job executes compose-smoke against built images — a Caddy regression fails the build
  > AC: Given the script header, When read, Then it names the three strike-class bugs it exists to catch (the validate-against-the-real-stack lesson made mechanical)
  > AC: Given the runtime budget, When measured, Then the smoke completes in ≤ 5 minutes
  > Spec: specs/planning-artifacts/epics.md#story-1-13
- [ ] Story 1.14: Author Photos & Bios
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
- [ ] Story 1.15: Infinite Scroll
  > > **Added 2026-11-23 — sprint change proposal** (Ledger ⑤; depends on Story 1.12).
  > As a **visitor browsing the catalog on a phone**
  > I want **long listings to keep loading as I scroll**
  > AC: Given a catalog/category/author listing, When the sentinel enters the viewport, Then the next page is fetched from the existing pagination data and appended as BookCards with an honest loading indicator, and the URL updates via `pushState`
  > AC: Given JavaScript disabled, When any listing is crawled, Then pagination links remain complete in the initial HTML (NFR-16 unaffected — this is an enhancement, not a replacement)
  > AC: Given appended results, When a screen reader listens, Then an `aria-live` region announces the addition politely; focus order and scroll restoration on Back remain correct
  > AC: Given the performance gates, When compose-smoke + Lighthouse run, Then LCP/p95 budgets still pass
  > Spec: specs/planning-artifacts/epics.md#story-1-15
- [ ] Story 1.16: Search Autocomplete
  > > **Added 2026-11-23 — sprint change proposal** (Ledger ⑥; depends on Story 1.12).
  > As a **practitioner who types a few letters and expects the book**
  > I want **suggestions as I type**
  > AC: Given `GET /api/suggest?q=…`, When queried, Then it returns top 5 books + 3 authors with the same Arabic normalization as search; p95 ≤ 100 ms measured
  > AC: Given typing in the search box, When requests fire, Then they are debounced (~250 ms) and superseded requests are aborted via `AbortController` — no zombie UI updates
  > AC: Given the suggestion popup, When used, Then it implements the RTL WCAG combobox pattern (`aria-expanded`, `aria-activedescendant`, arrow keys, Escape closes, focus returns to the input)
  > AC: Given Enter or a tapped suggestion, When activated, Then navigation goes to `/search/?q=…` (book suggestion → book page); with JS disabled, Enter still submits the search form
  > AC: Given the anti-abuse table, When tuned, Then `/api/suggest` gets its own 300/min/IP limit (60/min/IP is too tight for typing); `/api/search` keeps 60/min/IP
  > Spec: specs/planning-artifacts/epics.md#story-1-16
### The Five-Minute Edition — Frictionless Admin & Named Staff Accounts
> Goal: Chafika or Mohcine signs in as themselves with a 6-digit authenticator code and gets a new edition live in one sitting — clone the previous edition, shoot the jacket pair on the office phone, drop the summary scan into the Scanner Bridge, review the watermarked preview, publish — every change attributed, every form Arabic-first RTL, every stock state honest. The boss and the uncle manage helper accounts through a single `can_manage_users` flag; every lockout recovers self-serve with zero developer involvement. FR-13 is split into three stories: sign-in (2.1), account management (2.6), recovery (2.7).

- [x] Story 2.1: Named Staff Accounts & TOTP-Only Sign-In
- [x] Story 2.2: Admin Framework & Arabic RTL Shell
- [x] Story 2.3: Book/Edition Editor — RTL Forms, Stock States & Publish
- [x] Story 2.4: Clone-to-New-Edition
- [x] Story 2.5: Scanner Bridge Ingest UI & Jacket-Pair Capture
- [x] Story 2.6: Account Management via the Manager Flag
- [x] Story 2.7: Self-Serve Recovery — Magic Link & SSH Fallback
### The Seamless Inheritance — Legacy Migration & SEO Preservation
> Goal: The owner moves the legacy Django catalog into the new system without losing a record, a media asset, or a Google ranking: the import remaps books-as-unique-editions with 100% record-count reconciliation and a dry-run report that lists every skipped row; every cover and summary migrates through the watermarking ingest pipeline; a validated single-hop 301 map covers every legacy book URL; and the cutover runbook is scripted, checklisted, and rehearsed end-to-end before the live execution in Epic 4.

- [x] Story 3.1: Legacy Data Import Pipeline
- [x] Story 3.2: Legacy Media Migration
- [x] Story 3.3: 301 Redirect Map & Canonical Validation
- [x] Story 3.4: Cutover Runbook — Scripted & Rehearsed
### The Zero-Nephew Launch — Production Platform & Owner-Run Operations
> Goal: The shop goes live on a single droplet the owner controls without a developer: one-command deploy and restore, daily backups with a weekly automated restore test and admin-visible status, self-hosted dashboards plus a free external uptime probe, blocking performance gates proven under load — and the cutover executed per the rehearsed runbook with Google rankings preserved. No new FRs: this epic executes FR-14..16's live cutover and owns the operational NFRs (SC-4/NFR-13's home).

- [ ] Story 4.1: Production Deployment Platform
  > As a **the owner**
  > I want **a fresh VPS turned into the serving site by one documented command — and redeployment to stay one command forever**
  > So that **the shop's server is mine to run, not a developer's to visit**.
  > AC: Given a fresh 2 GB DigitalOcean droplet, When the Ansible playbook runs (`provision → harden → docker → stack → seed-restore`), Then SSH is hardened, the firewall is up, and the full Compose stack serves the site: app + Caddy 2.11 + builder + VictoriaMetrics + VictoriaLogs + Grafana + ntfy, with SQLite, media, and telemetry as volumes
  > AC: Given the ntfy service in the Compose stack, When provisioned by the Ansible role, Then its auth configuration (user/token database backing the orders-topic ACL) is provisioned, and Caddy exposes the ntfy endpoints only as required for authenticated device subscribe/publish — Story 5.3's protected topic has its enforcement home here (DR-3's perimeter holds on the notification plane)
  > AC: Given the droplet's 2 GB memory envelope, When the Compose stack is inspected, Then per-service `mem_limit`s are set (the app's limit sized above the ingest spike), a swap file is provisioned by the Ansible role, and the builder runs under a Node heap cap (`--max-old-space-size`); the builder defers while ingest jobs are processing, and the documented fallback is a vertical bump to 4 GB if measurement demands
  > AC: Given Caddy in front, When the site is served, Then Caddy's `file_server` is the server of record for web-static and media — the NFR-4 concurrency decision, consistent with Story 1.5 — with TLS issued and auto-renewed (NFR-9 by configuration), security headers + CSP set once at the proxy for all responses (CI-asserted since Story 1.1), media long-cache versioned URLs, HTML short-TTL/ETag, and `/api` + `/admin` carrying `X-Robots-Tag: noindex`; FastAPI serves the API and the admin SPA only
  > AC: Given a merge to `main` passing all gates, When CI completes, Then the multi-stage image is pushed to GHCR and Ansible deploys it with `alembic upgrade head`, the builder runs the first full prerender on-droplet against the live DB, and `deploy.sh` remains the documented manual wrapper for the same flow
  > AC: Given the Ansible fresh-VPS + seed-restore path, When exercised, Then it doubles as staging validation and the disaster-recovery rehearsal (the architecture's zero-cost, one-production-environment posture)
  > AC: Given the shop's secret material, When the deployment is inspected, Then secrets live only in the droplet's `.env` / rclone config — never in the repo
  > Spec: specs/planning-artifacts/epics.md#story-4-1
- [ ] Story 4.2: Self-Hosted Observability Plane
  > As a **the owner**
  > I want **the shop's health visible on my own dashboards — with alerts that reach my pocket through the same channel orders will use**
  > So that **I know about problems before customers do, with zero SaaS bills**.
  > AC: Given the FastAPI app, When it runs, Then OpenTelemetry instrumentation exports OTLP to VictoriaMetrics (metrics) + VictoriaLogs (logs) on the same VPS, and every request log carries a correlation ID, route, latency, and error stack when applicable
  > AC: Given Grafana OSS, When provisioned from `deploy/grafana/`, Then system-health dashboards exist for request rate, error rate, latency p95, and ingest-job health, with alert rules (error-rate, latency, backup failures) notifying through ntfy + email — one notification subsystem, several uses
  > AC: Given an error above warning severity, When it occurs, Then it is never silent: it appears in VictoriaLogs with severity filtering and, per rules, in an alert
  > AC: Given the admin's Arabic-RTL stats surface, When opened, Then it reads the shop's own `analytics_events` / `change_log` tables (server-side, no third-party trackers) and is ready to surface product usage as those events begin in later epics — DR-3's privacy regime honored
  > Spec: specs/planning-artifacts/epics.md#story-4-2
- [ ] Story 4.3: Backups, One-Command Restore & Weekly Verification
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
  > AC: Given the dangerous coincidence — a full Node rebuild triggered during a large-summary ingest, When both run concurrently on the 2 GB droplet, Then no OOM kills occur and page serving stays within budget — Story 4.1's memory controls (per-service mem_limits, the swap file, the builder heap cap, the builder-defers-while-ingesting rule) hold under exactly this scenario
  > AC: Given the results, When recorded, Then they attach to the launch checklist (Story 4.6) as pass/fail gates, not informational notes
  > Spec: specs/planning-artifacts/epics.md#story-4-5
- [ ] Story 4.6: Launch — Execute the Cutover & Verify
  > As a **the owner (launch night) and every visitor arriving from an old Google link**
  > I want **the rehearsed cutover executed live and the aftermath verified**
  > So that **the shop wakes up on its new site with rankings, content, and dignity intact**.
  > AC: Given Epics 1–3 complete, the ops plane green (4.1–4.5), and the CSP-hydration verification green (Story 1.12 probe re-run + Story 1.13 compose-smoke through the production-shaped stack) — flip gate added 2026-11-23, sprint change proposal, When launch night arrives, Then the rehearsed runbook executes live in order: Search Console baseline captured on the legacy site → admin freeze → final legacy import → 301 map activation → DNS flip → post-cutover crawl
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
