---
date: 2026-11-22
author: BMad
inputDocuments: [_bmad-output/planning-artifacts/product-brief-dalfk-ng-2026-11-22.md]
generator: _bmad/lite/create-prd.md
projectType: Web App
domain: Legal publishing / bookselling (Arabic-first, Morocco)
status: approved
lastEdited: 2026-11-22
stepsCompleted: [step-e-01-discovery, step-e-02-review, step-e-03-edit]
editHistory:
  - date: 2026-11-22
    changes: "Validation-driven revision (per the 2026-11-22 validation report): what's-new shelf FR-32 + J-10 tracked-arrival journey + SC-11 ad clause; §8/§9 machine hygiene (actor headers, FR-12 trace fix, trace reciprocation, NFR context notes, FR-29 pilot exit criterion, NFR-10 upload limits); DR-3 Law 09-08 completion + NFR-17 backup clause; price display with cart-computed totals (FR-2/FR-17/FR-18); SMART tightenings (FR-6, FR-8, FR-13, FR-27, FR-30)"
  - date: 2026-11-22
    changes: "Run-2 polish: FR-24 packing slip carries the computed total as preparer guidance; FR-26 window interplay with FR-32 clarified (full change log, not the 30-day shelf window); SC-8 numeric floor (≥ 10 web-sourced orders/month by the third full month after R2 launch)"
  - date: 2026-11-22
    changes: "Owner sign-off: SC-8 floor, FR-24 slip total, and FR-26 full-history behavior (kept for R3 — anonymous, no login) confirmed by owner; Gulf page name standardized to 'Gulf welcome mat'; §8 preamble claim softened (team terms kept, glossed in place); FR-12 and FR-15 traces reciprocated (J-4, DR-1); droplet vocabulary replaced with single-server in NFR notes; librarians and class-chat share signal confirmed out of scope"
  - date: 2026-11-22
    changes: "ARCH-driven delta fold (per the architecture doc's flagged owner corrections): FR-13 superseded — named staff accounts (boss, Chafika, Mohcine, the uncle + manager-created helper accounts), identical working permissions, single can_manage_users flag held by boss + uncle, no RBAC, attribution on every catalog/order/account mutation; staff auth = account name + 6-digit Google Authenticator code (TOTP-only, no staff passwords; owner keeps password + optional TOTP), per-account recovery (manager re-issued QR for lost phones; owner magic link + one-command SSH fallback); FR-21/NFR-11 parrot WhatsApp leg → self-hosted ntfy push (60-second promise and channel count unchanged; WhatsApp stays free tap-to-chat + prefilled checkout); consistency sweep: §3 R2 summary, §3 out-of-scope RBAC rationale, §6 approach #1, §7 stack constraints, J-5 wording, NFR-17 credential inventory"
  - date: 2026-11-22
    changes: "IR disposition fold (per the implementation-readiness run, owner-confirmed 2026-11-22, folding the VA + run-3 disposition ledgers): FR-12 acceptance now states the regeneration window explicitly — 'reflected on the public page on next load after the regeneration window (target ≤ ~3 minutes at catalog size)' — making the accepted architectural semantics contractual; FR-13's attribution criterion now carries its in-row verification instrument ('verified by change-log inspection'); §1 team-size gloss — 'the three-person shop — plus family hands on the accounts —' with the §6 Admin cell aligned; SC-12 'Gulf page' → 'Gulf welcome mat'"
---

# PRD: dalfk-ng — Dar Al Afak Digital Storefront Rewrite

## 1. Executive Summary

dalfk-ng rewrites Dar Al Afak's 2019-era static catalog — the digital storefront of Morocco's leading Arabic law-book publisher, which edits and distributes ~90% of the country's Arabic legal titles — into a mobile-first, RTL-first catalog and order-request platform: visitors can evaluate a book above the fold, trust its edition currency, look inside a watermarked scan, and request an order without payment or accounts, while the three-person shop — plus family hands on the accounts — runs every sale from one dual-channel Order Ledger closed by phone and WhatsApp. Differentiators: edition trust as a first-class object (Edition Passport + Edition Archive), WhatsApp-native account-free ordering, the watermark-protected Filigrane Fortress summary corpus, and a Zero-Nephew admin the owner runs without developer help. Target users: law students and practicing attorneys on phones, provincial bookshops that restock without accounts, law professors as ambassador-authors, and GCC buyers. Three releases: (1) The Dignified Relaunch — catalog, frictionless admin, full data/media migration with 301-redirect SEO preservation; (2) Orders Without Ceremony — the WhatsApp-native order pipeline; (3) Demand Creation & the Moat — restock radar, social flywheel, and search-inside that never exposes raw text.

## 2. Success Criteria

Each criterion is specific, measurable, attainable within a three-person shop's constraints, relevant to a business objective, and traceable to the product brief.

| ID | Success criterion | Measurement method & target | Release | Trace (brief source) |
|----|-------------------|----------------------------|---------|----------------------|
| SC-1 | Public pages are dignified on weak 3G phones | Mobile Lighthouse ≥ 90 on home, catalog, and the 10 most-visited book pages; Lighthouse CI at launch, then weekly | R1 | User success metric (Youssef); KPI table |
| SC-2 | Google rankings survive the rewrite | Search Console impressions and clicks ≥ the pre-migration baseline within 3 months of relaunch; baseline captured before cutover, compared monthly | R1 | Business objective (SEO moat); KPI table |
| SC-3 | A new edition enters the catalog in one sitting | Trained staff complete clone → jacket-pair capture → scan ingest → publish in < 5 minutes, timed in acceptance trials and re-timed on 3 real editions in the first month | R1 | KPI table (admin efficiency) |
| SC-4 | The owner stops calling his nephew | Developer help requests: 0 per month from R1 launch onward; owner's own count | R1 | User success metric (shop team); KPI table |
| SC-5 | The content moat is protected from day one | 100% of migrated and newly ingested scans watermarked; ingest pipeline logs plus a monthly random 5% asset audit | R1 | Business objective (protect the moat); KPI table |
| SC-6 | Migration loses nothing | 100% record-count reconciliation of active books, authors, categories, and media between legacy dump and new database; 0 legacy book URLs returning 404 (all 301) | R1 | MVP scope: full data migration; SEO preservation |
| SC-7 | Every order gets a same-day human close | 100% of orders receive first staff contact the same working day; measured from Order Card timestamps | R2 | User success metric (shop team); KPI table |
| SC-8 | The web order channel opens and grows | ≥ 10 web-sourced orders/month by the third full month after R2 launch, then month-over-month growth; ledger source report month-over-month | R2 | Business objective; KPI table |
| SC-9 | The ledger becomes the single truth | ≥ 90% of phone/WhatsApp orders entered into the ledger the same working day they arrive; weekly source-field audit vs. staff recall | R2 | KPI table (ledger adoption) |
| SC-10 | Zero lost orders | Weekly reconciliation: every order that arrived on any channel exists in the ledger; target 0 missing | R2 | KPI table (lost orders) |
| SC-11 | The moat starts creating demand | Search-inside usage and long-tail impressions grow after the 50-book OCR pilot; ≥ 1 social post per new book via the flywheel; stand QR scans tracked per event; ad-campaign landings reported per campaign | R3 | KPI table (moat, social, physical); §3 R3 (Meta ads alignment) |
| SC-12 | Invisible revenue lines become visible | Contact taps on the Gulf welcome mat (R2) and Publish-With-Us path (R3) are tracked and non-zero within 3 months of each page shipping; page analytics | R2/R3 | Business objective (surface revenue lines) |

## 3. Product Scope

### Release 1 (MVP) — "The Dignified Relaunch"

1. Mobile-first Arabic UI — full RTL, scholarly typography, fast on weak 3G, prerendered for SEO.
2. Book pages with the Edition Passport — edition number, print date, supersedes/superseded-by links, honest stock state (available / out of stock / out of print), fixed retail price, publisher attribution ("Édité par Dar Al Afak" vs "Distribué pour [X]").
3. "Look inside" — the scanned summary promoted from buried attachment to first-class feature, watermarked at ingest.
4. Author pages — photo, bio, all books and editions, shareable link.
5. WhatsApp share cards — OpenGraph meta so links unfurl with cover + Arabic title + author.
6. Legal-structure search — results grouped by type (the code, its commentaries, related doctrine); exact-match full-text search acceptable for v1.
7. Frictionless admin — clone-to-new-edition, jacket-pair cover capture, Scanner Bridge ingest with server-side cleanup and watermarking, autocomplete-first relations, Arabic-first RTL forms.
8. Full data migration — legacy SQL dump remapped to the books-as-unique-editions schema (authors M2M, categories, editions, dimensions, stock states); front cover, back cover, and summary PDF per book migrate as watermarked assets.
9. SEO preservation — a 301 redirect map for every legacy book URL.
10. What's-new shelf — a public, dated listing of the latest editions and restocks on the home page; the R3 Restock Radar later personalizes it ("what's new since you last looked").

**Decision gate to Release 2:** catalog relaunched with Google rankings intact and the team entering books confidently. Deferred items revisited only after Release 2 metrics prove the team trusts the order pipeline.

### Release 2 — "Orders Without Ceremony"

Client-side cart without accounts that computes the running total from fixed per-book prices; checkout = name + phone + city + note (web form or prefilled WhatsApp message), the computed total carried on the order as guidance for the order preparer; one dual-channel Order Ledger (web + WhatsApp + manually entered phone orders); Order Card with three taps of truth (contacted → prepared → done/cancelled); parrot notifications (tablet sound + self-hosted ntfy push + email); tap-to-act phone links; returning-customer recognition by phone number; printable packing slip; Gulf welcome mat.

### Release 3 — "Demand Creation & the Moat"

Restock Radar ("what's new since you last looked") — the personalized layer over the R1 what's-new shelf; new-book social flywheel (catalog entry generates the social post); stand QR posters with per-event tracking; OCR-backed search-inside over the summary scans (internal index only — the watermarked PDF stays the only public artifact); Publish-With-Us expansion; Meta ads landing alignment.

### Out of scope — firm rejections (never, not deferred)

- Online payment — orders complete by phone/WhatsApp after staff contact.
- Reseller accounts, negotiated discounts, wholesale price mirrors — resellers peek and order like everyone else.
- Customer accounts — the phone number is the identity.
- RBAC / roles-and-permissions machinery — trust IS the permission system (named staff accounts with identical working permissions; a single `can_manage_users` flag, not a role hierarchy).
- Carrier picker / shipping calculator — shipping is a per-order human judgment call.
- AI-rewritten legal text — only OCR of authentic publisher scans, and only as an internal index.

### Beyond (2–3 years)

The trusted home of Moroccan legal publishing: authors as voluntary ambassadors, one ledger as the single truth of all sales across web/WhatsApp/phone, and a three-person shop running the whole thing without a developer on call.

## 4. User Journeys

Universal property: **no onboarding, ever** — no accounts, no sign-up; the phone number is the only returning-customer identity.

| ID | Persona & context | Journey steps | Success signal | Maps to | Release |
|----|-------------------|---------------|-----------------|----------|---------|
| J-1 | Youssef, law student, Rabat, 23:10, weak 3G, arrives from Google or a class-group WhatsApp share | Opens book page → sees title, cover, availability, order path above the fold → taps "look inside" and scans the watermarked summary → shares the link back to the class group | Page answers "what is this and can I get it" in ≤ 5s on 3G; the link unfurls with cover + Arabic title | FR-1, FR-2, FR-4, FR-6, FR-7; SC-1 | R1 |
| J-2 | Maître Benkirane, attorney, Casablanca, deep link, 15 minutes between meetings | Opens book page → reads the Edition Passport (edition number, print date) → taps "superseded by the 2024 edition →" → lands on the current edition → later browses the Edition Archive ("the code as it stood in 2019") | Edition truth without a phone call; the owner's proxy measure — customers calling to ask which edition is current — falls toward zero | FR-2, FR-3, FR-8 | R1 |
| J-3 | Haj Larbi, bookshop owner, Oujda, restocks twice a month, no reseller account by design | Opens category / what's-new shelf → checks honest stock states → follows successor links → orders: by phone (R1); via cart + one-screen checkout or prefilled WhatsApp (R2); on return visits sees "new since your last visit" via Restock Radar (R3) | Restock plan built on truth; the order lands in the ledger | FR-1, FR-12, FR-32; FR-17, FR-18; FR-26; SC-8 | R1/R2 (Restock Radar: R3) |
| J-4 | Chafika or Mohcine, shop team, new edition arrives from the printer | Opens admin → clones the previous edition → edits edition number/print date → shoots the front/back cover on the office phone → drops the summary scan into the Scanner Bridge (auto cleanup + watermark) → reviews → publishes → (R3) taps "generate social post" | New edition live in < 5 minutes; scan watermarked with zero manual steps; (R3) social post in ≤ 1 minute | FR-9, FR-10, FR-11, FR-12, FR-13; FR-27; SC-3, SC-4, SC-5 | R1 (social post: R3) |
| J-5 | Shop team, an order lands (web / WhatsApp / phone) | Parrot sounds on the tablet; a push alert and email arrive → opens the Order Card in the ledger → taps the customer's number → confirms by call or WhatsApp → marks contacted → prepared → done (or cancelled) → prints the packing slip | Order acknowledged the same working day; three taps of truth; zero lost orders | FR-13, FR-18, FR-19, FR-20, FR-21, FR-22, FR-23, FR-24; SC-7, SC-9, SC-10 | R2 |
| J-6 | Law professor / trainee author | Views own author page (photo, bio, works, editions) → shares the link with colleagues and students → a prospective author opens the Publish-With-Us path → starts a WhatsApp inquiry | Authors promote their own pages; publishing-services inquiries arrive through the site | FR-5 (R1); FR-30 (R3); SC-12 | R1/R3 |
| J-7 | Gulf buyer (GCC states), already calls today; site says nothing | Lands on the Gulf welcome mat → reads how to order abroad (WhatsApp/email, per-order shipping quote, bank transfer) → starts the WhatsApp conversation | International inquiries visible and tracked | FR-25; SC-12 | R2 |
| J-8 | Practitioner, daily reference use | Searches inside the summary corpus → page-level hits → opens the watermarked PDF at the right page; raw text never reaches the browser | Corpus becomes a daily reference; growth after the 50-book pilot | FR-29; SC-11 | R3 |
| J-9 | The owner, migration cutover | Exports the legacy SQL dump → import remaps books-as-unique-editions, authors M2M, categories, dimensions, stock states → media migrates as watermarked jacket pairs + summaries → the 301 map flips every legacy URL → rankings hold | Record counts reconcile; legacy crawl is 100% 301; Search Console at parity within 3 months | FR-14, FR-15, FR-16; SC-2, SC-6 | R1 |
| J-10 | New visitor via a tracked surface — scans a stand QR poster at a book fair or law-faculty event, or taps a Meta ad in-feed | Scans the poster (or taps the ad) → lands on the tagged book page or the what's-new shelf → checks edition, stock, and the order path → orders by phone or via the cart/WhatsApp checkout | Event and campaign arrivals are counted separately in analytics; tracked surfaces become a measurable source of orders | FR-28, FR-31; SC-11 | R3 |

## 5. Domain Requirements

Detected domain: **legal publishing / bookselling**. The brief carries LegalTech signals (legal, law, attorney), but the product is a publisher's storefront, not legal-practice software — attorney-client privilege, court integration, and bar-regulation requirements do not apply. Publishing and Moroccan e-commerce obligations do:

- **DR-1 Copyright & content protection (the Filigrane Fortress — constitutional).** Every cover and summary scan is watermarked at ingest, before publication. Any OCR (Release 3) is an internal search index only; raw OCR text is never sent to the browser; the watermarked PDF remains the only public artifact. Traces: SC-5, FR-4, FR-10, FR-15, FR-29.
- **DR-2 Authenticity over convenience (firm rejection).** No AI-rewritten or AI-summarized legal text is ever published. Displayed legal content originates exclusively from publisher scans and catalog metadata.
- **DR-3 Personal data (Morocco Law 09-08 / CNDP regime).** Checkout collects the minimum: name, phone, city, note. No accounts, no payment data, and all customer data resides on the shop's own single server. Retention: personal identifiers (name, phone, city, note) are kept 24 months after order completion, then automatically reduced to anonymized order statistics — order records double as the shop's sales history, so the record survives while the identity does not; a customer's deletion request overrides this schedule and executes through the one-action staff path. Access and rectification: a customer may request a copy of, or corrections to, their stored data through the same one-action staff path as deletion. CNDP formality: the owner, as responsible party, completes the CNDP prior declaration before Release 2 checkout launches — the point personal-data collection begins. Backups: deletion applies to the live database immediately and propagates to the rotating daily backups as each ages out of its documented retention window; backups are never queried directly as customer records.
- **DR-4 Distance selling (Morocco Law 31-08 consumer-protection context).** The site presents ordering as a request confirmed by a human, never as instant fulfillment: no online payment means no PCI-DSS scope; order surfaces must not imply automatic commitment — stock honesty plus explicit "we confirm by phone/WhatsApp" framing.
- **DR-5 Arabic-first language duty.** The entire UI is Modern Standard Arabic with full RTL. Mixed-language catalog metadata (Arabic/French, e.g., "Édité par Dar Al Afak") renders faithfully in its original language.
- **DR-6 Edition truth as editorial responsibility.** Superseded editions remain publicly accessible (Edition Archive) but unambiguously marked non-current. The publisher's authority over "which edition is the law as it stands" is a trust obligation, not just a feature.

## 6. Innovation Analysis

| Dimension | dalfk-ng | Incumbent site | Generic e-commerce platforms | Social-only selling |
|-----------|----------|----------------|------------------------------|---------------------|
| Edition trust | Edition Passport, supersedes links, Edition Archive — the edition is a first-class object | Flat rows; 3rd and 4th editions indistinguishable | Variants treated as SKUs, no currency story | None |
| Orders | WhatsApp-native, account-free, one ledger across web/WhatsApp/phone | None — transactions leak to phone with no shared record | Accounts + payment + carrier machinery that fights a 3-person shop | Chat history as the ledger (fragile, unsearchable) |
| Content moat | Watermarked summaries now; search-inside later without ever exposing text | Scans buried as invisible attachments | Not applicable | None |
| Admin | Clone-to-edition, Scanner Bridge, Zero-Nephew target | Django 2.0 ceremony; owner dependent on nephew | Over-featured; RBAC for a three-person shop (plus family hands) | Manual posting per book |
| Stock | Honest 3-state displayed as a sales argument | Absent or silent (non-delivery wrecks restocking) | Generic in-stock flags | Verbal |
| Look | Modern Arabic dignity, RTL-first, scholarly typography | 2019 desktop-era on a mobile-majority audience | Generic templates, LTR assumptions | Platform-constrained |

Novel approaches:

1. **Trust IS the permission system** — named staff accounts with identical working permissions and a single `can_manage_users` flag; RBAC rejected as over-engineering. Every catalog, order, and account mutation records who did it — attribution without permission ceremony.
2. **Phone number as identity** — returning customers recognized by number; no onboarding, ever.
3. **Catalog entry = marketing event** — publishing a book generates its social post in one tap (R3), so the catalog never goes stale and marketing never waits.
4. **Search visibility without text exposure** — search-inside over an internal OCR index; the moat is published but never copyable.

## 7. Project-Type Requirements (Web App)

### Platform & devices

- Mobile-first responsive; primary reference viewport 360×640 (a 2016-era Android); every public page fully functional there on a weak 3G connection.
- Browser matrix: Chrome and Safari on Android 6+ / iOS 12+; latest two versions of Chrome, Firefox, Safari, Edge on desktop.
- No native apps, no CLI — the public site and the admin are the only surfaces.

### SEO (the moat's substrate)

- All public routes prerendered/SSR: complete HTML (title, cover, stock, edition fields) present without client JS.
- Unique Arabic title and meta description per book and author page; OpenGraph + Twitter cards for clean WhatsApp unfurls.
- 301 redirect map: every legacy book URL → its new URL, single hop; XML sitemap; canonical URLs.
- Structured data on book pages enabling edition-aware SERP snippets.
- Search Console baseline captured before cutover; monitored monthly against SC-2.

### Stack & deployment constraints (binding decisions from the brief; the architecture doc will detail)

- Prerendered/SSR React + FastAPI + SQLite on a single cheap DigitalOcean droplet.
- Admin served from the same host; named staff accounts with a single `can_manage_users` flag; no RBAC.
- Media pipeline: admin/Scanner Bridge uploads processed server-side — cleanup + watermark at ingest.
- Search: exact-match full-text search acceptable for v1; Arabic tokenization revisited for R3 search-inside.
- Notifications: three channels — shop-tablet sound, self-hosted ntfy push, email; no paid notification APIs (WhatsApp remains free tap-to-chat only).
- Daily automated backups; restore is a documented one-command operation the owner can run (Zero-Nephew).

### Accessibility

- WCAG 2.1 AA on all public pages; `lang="ar" dir="rtl"`; keyboard navigable; Arabic screen-reader labels; contrast within the scholarly palette.

## 8. Functional Requirements

Each FR states a capability (not an implementation), carries test criteria, and traces to a journey (J-x) or success criterion (SC-x). Requirement-level language throughout, except a few established team terms (parrot notification, Filigrane Fortress, Zero-Nephew) kept and glossed where they appear.

### Release 1 — Public catalog

| ID | Capability (users can…) | Acceptance criteria | Trace | Release |
|----|--------------------------|---------------------|-------|---------|
| FR-1 | Browse the catalog: paginated catalog and category/author listing pages, filterable by stock state, each indexable | Every category page lists its books paginated ≤ 24/page; filters return correct sets; pages contain full content with JS disabled | J-1, J-3; SC-2 | R1 |
| FR-2 | Get the five-second answer on a book page: title, cover, author(s), edition number, print date, stock state, fixed retail price, publisher attribution, order path — visible without scrolling | Field-by-field check on the 50 most-visited titles at 360×640: all fields above the fold; attribution distinguishes "Édité par Dar Al Afak" from "Distribué pour [X]" | J-1, J-2; SC-1 | R1 |
| FR-3 | Follow edition relationships: supersedes/superseded-by as one-tap links | Every book with a predecessor or successor shows a working link; relation graph enforced acyclic at save | J-2 | R1 |
| FR-4 | Look inside: open the watermarked summary scan from the book page | Present on every book whose source has a summary; reachable in ≤ 2 taps; served PDF carries the watermark; ingest optimizes size (median ≤ 5 MB) | J-1; DR-1 | R1 |
| FR-5 | Visit author pages: photo, bio, all works with their editions, shareable canonical link | Every author with ≥ 1 book has a page; WhatsApp unfurl verified on Android and iOS | J-6 | R1 |
| FR-6 | Search with legal structure: results grouped by type (the code, its commentaries, related doctrine) | Exact-match Arabic query for a code returns the code and its commentaries grouped; p95 response ≤ 1s on the full migrated catalog; the empty state echoes the query and offers 3 category links plus a browse CTA | J-1; NFR-5 | R1 |
| FR-7 | Share book and author links that unfurl cleanly in chat | OG tags validated on all templates; WhatsApp preview renders cover + Arabic title + author on Android and iOS | J-1 | R1 |
| FR-8 | Use the Edition Archive: superseded editions remain public, clearly marked non-current, with legal-historical framing | A superseded book page shows a visible non-current badge, the successor link, and a dated archive line ("the code as it stood in [year]"); no superseded edition is presented as current | J-2; DR-6 | R1 |
| FR-32 | Browse the what's-new shelf: a public, dated listing of the latest editions and restocks (the surface FR-26's Restock Radar later personalizes for return visitors) | Entries cover new editions and titles whose stock state changed to available, newest first, bounded to the last 30 days; each entry shows the book's current honest stock state; the shelf sits on the home page and is reachable in one tap from catalog and category pages; prerendered and indexable like the rest of the catalog | J-3 | R1 |

### Release 1 — Admin

| ID | Capability (staff can…) | Acceptance criteria | Trace | Release |
|----|--------------------------|---------------------|-------|---------|
| FR-9 | Create a new edition by cloning an existing book: authors, category, dimensions, and relations carried over for editing | Clone + edit + publish path with zero orphan fields; combined with FR-10/FR-11 meets SC-3 (< 5 minutes timed end-to-end) | J-4; SC-3 | R1 |
| FR-10 | Capture the jacket pair in the admin and ingest summary scans via the Scanner Bridge with automatic server-side cleanup and watermarking | 100% of ingested assets watermarked with zero manual steps; capture works on the office phone's camera; metadata stripped from stored files | J-4; SC-5, DR-1 | R1 |
| FR-11 | Work in Arabic-first RTL forms with autocomplete-first author/category/relation pickers | Selecting an existing author or category requires no create-entity dialog; Arabic inputs default to RTL | J-4; SC-3 | R1 |
| FR-12 | Set stock states per edition: available / out of stock / out of print | A state change is reflected on the public page on next load after the regeneration window (target ≤ ~3 minutes at catalog size); out-of-print pages show the successor link when one exists | J-3, J-4; SC-8 | R1 |
| FR-13 | Sign in to the admin as a named staff account — each person who works the catalog signs in as themselves (boss, Chafika, Mohcine, the uncle, plus any helper account a manager creates later), with identical working permissions for all except a single `can_manage_users` flag held by the boss and the uncle; either flagged manager can add or deactivate staff accounts | Staff log in with account name + 6-digit Google Authenticator code — TOTP-only, no staff passwords (the owner's account keeps a password, with optional TOTP, plus the flag); no roles/permissions UI exists anywhere beyond the one flag per account; every catalog, order, and account-management mutation records the acting account — verified by change-log inspection; recovery is self-serve per account — a manager re-issues the enrollment QR for a staff member's lost phone (old secret invalidated), and a locked-out owner recovers via emailed magic link plus a documented one-command SSH fallback — no developer | J-4, J-5; SC-4 | R1 |

### Release 1 — Migration

| ID | Capability (the migration pipeline can…) | Acceptance criteria | Trace | Release |
|----|-----------|---------------------|-------|---------|
| FR-14 | Migrate catalog data: books as unique editions, authors (M2M), categories, dimensions, stock states remapped from the legacy SQL dump | Record-count reconciliation covers 100% of active records; field-level spot check on 50 books; dry-run report lists every skipped row — nothing silently dropped | J-9; SC-6 | R1 |
| FR-15 | Migrate media: front cover, back cover, summary PDF per book become the edition's watermarked jacket pair + summary asset | Every migrated book has all source-present assets, watermarked at ingest; source-missing assets reported in the dry-run report, never silently dropped | J-9; SC-5, SC-6, DR-1 | R1 |
| FR-16 | Preserve rankings: every legacy book URL returns a single-hop 301 to its new URL | Full crawl of the legacy URL list: 100% 301, 0 404/410, 0 redirect chains; Search Console shows no coverage errors on legacy paths | J-9; SC-2 | R1 |

### Release 2 — Orders Without Ceremony

| ID | Capability (users/staff can…) | Acceptance criteria | Trace | Release |
|----|-----------|---------------------|-------|---------|
| FR-17 | Use a cart without an account: add, remove, adjust quantities | Cart survives page reload; works on a 2016-era Android; every add/remove/quantity change updates the total from fixed per-book prices; no sign-up step exists anywhere in the flow | J-3 | R2 |
| FR-18 | Check out in one screen: submit name + phone + city + note, or send the same order as a prefilled WhatsApp message | Phone validated for Moroccan and GCC formats; the web form creates a ledger entry automatically (source = web) carrying the computed total; the WhatsApp option opens a prefilled message including the total (source = WhatsApp, entered per FR-19); checkout surfaces carry the "we confirm by phone/WhatsApp" framing (per DR-4) | J-3, J-5; SC-8 | R2 |
| FR-19 | Run one Order Ledger: web (automatic), WhatsApp (staff-entered), and phone (staff-entered) orders in one list with source, timestamps, and customer phone | Simulated orders from all three sources appear correctly tagged; staff enter a WhatsApp/phone order in ≤ 30 seconds via a single form | J-5; SC-9, SC-10 | R2 |
| FR-20 | Progress each order with three taps of truth: contacted → prepared → done/cancelled | Each transition is one tap and logs a timestamp; cancelled is distinct from done; any order still uncontacted after 4 working hours is visually flagged in the ledger | J-5; SC-7 | R2 |
| FR-21 | Hear every order: parrot notification on arrival (tablet sound + self-hosted ntfy push + email) | All three channels delivered within 60 seconds, measured over 10 consecutive test orders | J-5; NFR-11 | R2 |
| FR-22 | Act on an order in one tap: the customer's number in the Order Card initiates a call or a WhatsApp conversation | On the shop's Android tablet, both intents open the correct app with the number preloaded | J-5 | R2 |
| FR-23 | See a returning customer's order history when their phone number recurs | An order from a previously seen number displays that customer's prior orders; no account creation anywhere | J-5 | R2 |
| FR-24 | Print a packing slip per order | Prints correctly on the shop's printer for a mixed-quantity order: items, city, note, and the computed total as preparer guidance | J-5 | R2 |
| FR-25 | Read the Gulf welcome mat: how to order from the GCC (WhatsApp/email, per-order shipping quote, bank transfer) | Page live with OG card; contact taps counted in analytics | J-7; SC-12 | R2 |

### Release 3 — Demand Creation & the Moat

| ID | Capability (users/staff can…) | Acceptance criteria | Trace | Release |
|----|-----------|---------------------|-------|---------|
| FR-26 | Use Restock Radar: see "new since your last visit" (new editions + restocks) without an account | A return visit surfaces only post-last-visit changes; works for anonymous visitors; reads the full change log since the last visit, not the FR-32 shelf's 30-day window — a long absence surfaces everything missed | J-3 | R3 |
| FR-27 | Generate the social post in one tap from a published book | ≥ 1 post per new book; per-channel format (Facebook/Instagram image + Arabic copy + link); ≤ 1 minute of staff effort; zero developer steps | J-4; SC-11 | R3 |
| FR-28 | Print stand QR posters per book/event that land on the book page with scans tracked per event | A scan from a printed poster opens the correct page; per-event scan counts reported separately | J-10; SC-11 | R3 |
| FR-29 | Search inside the corpus (Filigrane Fortress): page-level hits over summary scans that open the watermarked PDF; raw text never exposed | Launched after a 50-book pilot whose exit criterion is met — on a fixed 20-query Arabic test set over the pilot corpus, the expected page hit appears in top-3 results for ≥ 80% of queries; network inspection of search responses shows no raw OCR text; the watermarked PDF remains the only public artifact | J-8; SC-11, DR-1 | R3 |
| FR-30 | Take the Publish-With-Us path: the publishing-services offer with a WhatsApp inquiry flow | Inquiry opens WhatsApp with a prefilled message; contact taps counted in analytics; the inquiry flow links back to the author-page catalog of published works | J-6; SC-12 | R3 |
| FR-31 | Land ad campaigns on the what's-new shelf with per-campaign tracking | Distinct campaign URLs report separately in analytics | J-10; FR-32; SC-11 | R3 |

## 9. Non-Functional Requirements

Each NFR follows: the system shall [metric] [condition] [measurement method].

| ID | Requirement |
|----|-------------|
| NFR-1 | The system shall score ≥ 90 on mobile Lighthouse for home, catalog, and the 10 most-visited book pages, measured by Lighthouse CI at launch and weekly in production (protects the 3G-first audience: SC-1's weak-network promise). |
| NFR-2 | The system shall deliver a complete first view of any public page in ≤ 1 MB compressed (HTML + CSS + JS + above-fold images) on the 10 most-visited book pages, measured by network capture on a cold cache (the weak-3G data budget behind J-1's ≤ 5 s answer). |
| NFR-3 | The system shall render the largest contentful paint of any public page template in ≤ 2.5 s under simulated mobile throttling, measured by Lighthouse CI (perceived speed is part of the dignified first impression on mid-tier phones). |
| NFR-4 | The system shall serve prerendered public pages with p95 server response ≤ 200 ms under 100 concurrent users, measured by a pre-launch load test (the single-server stack must hold under launch-traffic spikes). |
| NFR-5 | The system shall return catalog search results with p95 ≤ 1 s under 100 concurrent users on the full migrated catalog, measured by a pre-launch load test (a slow legal-structure search loses the attorney mid-lookup — protects FR-6). |
| NFR-6 | The system shall maintain ≥ 99.5% monthly uptime, measured by an external monitor probing every 5 minutes (target reflects the deliberate single-server deployment). |
| NFR-7 | The system shall produce daily automated backups of the database and media library, verified by an automated weekly restore test (record counts reconciled; 5 random summary PDFs readable), with backup status visible in the admin (the whole business lives on one server; restore must stay owner-runnable — the Zero-Nephew bar). |
| NFR-8 | The system shall watermark 100% of published scans at ingest — migration and ongoing — measured by ingest pipeline logs plus a monthly random 5% asset audit (one unwatermarked scan leaks the moat — the Filigrane Fortress's enforcement layer, SC-5). |
| NFR-9 | The system shall serve all traffic over HTTPS with an A-grade TLS configuration and auto-renewed certificates, measured by an external TLS scan at launch and after each renewal (customer phone numbers travel these wires — encrypted transport is the trust floor). |
| NFR-10 | The system shall accept only validated image/PDF uploads — JPEG, PNG, or WebP images ≤ 15 MB each and PDFs ≤ 50 MB each — processed server-side with metadata stripped, measured by malicious-upload attempts in acceptance tests, all rejected or sanitized (the Scanner Bridge's phone-camera inputs arrive large and untrusted; ingest processing is what keeps served summaries at FR-4's ≤ 5 MB median). |
| NFR-11 | The system shall deliver all three notification channels (tablet sound, self-hosted ntfy push, email) within 60 seconds of order creation, measured over 10 consecutive test orders per release (the same-day human close at SC-7 starts with the parrot being heard). |
| NFR-12 | The system shall enable a trained staff member to complete a new-edition entry (clone → jacket pair → scan ingest → publish) in ≤ 5 minutes, measured by timed trials — each staff member, 3 editions — before R1 sign-off. |
| NFR-13 | The system shall require zero developer intervention for routine operations (catalog entry/edit, stock changes, media ingest, social post generation, order processing, backup review), measured by the owner's monthly count of help requests (target: 0). |
| NFR-14 | The system shall conform to WCAG 2.1 AA: zero critical automated-scan violations on all public routes per release, plus a manual keyboard and Arabic screen-reader pass on home, book, author, checkout, and ledger pages (dignity includes screen-reader users — Arabic assistive access is part of DR-5's language duty). |
| NFR-15 | The system shall be fully functional on Android 6+ Chrome, iOS 12+ Safari, and the latest two versions of desktop Chrome/Firefox/Safari/Edge, verified by a manual pass on three reference devices (2016-era Android, modern Android, recent iPhone) before each release (the audience's real devices — the cracked 2016 Android is the median customer, not an edge case). |
| NFR-16 | The system shall serve complete prerendered HTML for the 100 most-visited public URLs (title, cover, stock, edition fields present with JS disabled), measured by a scripted no-JS crawl at launch and monthly (crawlers and weak browsers get the whole page without executing JS — the SEO moat's substrate). |
| NFR-17 | The system shall store only name, phone, city, and note per order (no payment data; the only stored credentials are the admin accounts' — the owner's password and per-account authenticator secrets), and shall let staff delete a customer's data in one action, verified by database inspection after a deletion test; the same test verifies the deletion propagates to rotating backups once they age past the documented retention window (per DR-3). |
| NFR-18 | The system shall render all UI strings in Arabic with full RTL while preserving catalog metadata in its original language (Arabic/French), verified by a native-speaker review pass at R1 sign-off (DR-5's language duty: an Arabic-first interface without corrupting French catalog citations). |
