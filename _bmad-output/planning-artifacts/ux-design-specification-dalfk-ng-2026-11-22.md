---
stepsCompleted: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14]
lastStep: 14
inProgress: none
status: complete
completed: 2026-11-22
lastEdited: '2026-11-22'
editNote: 'IR disposition fold applied per implementation-readiness-report-dalfk-ng-2026-11-22.md — VA-N2 parrot spots fixed to ntfy, VA-N3 + IR-found #A02B4C remnants aligned to sampled #BE1348, FR-13 trace row + two-login remnants aligned to the named-accounts model, team-size line glossed (uncle = family hands with the manager flag)'
workflowStatus: _bmad-output/workflow-status.md
mockups: _bmad-output/planning-artifacts/ux-design-directions.html (locked direction: 1)
handoffDocument: _bmad-output/planning-artifacts/ux-design-workflow-handoff.md
inputDocuments:
  - _bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22.md
  - _bmad-output/planning-artifacts/product-brief-dalfk-ng-2026-11-22.md
  - old-website-screenshots
  - logo_daralafak.png
project_name: dalfk-ng
date: 2026-11-22
author: BMad
mode: create
---

# UX Design Specification dalfk-ng

**Author:** BMad
**Date:** 2026-11-22

---

## PRD Traceability

Every PRD functional requirement is addressed by this specification. This table maps each FR to the section that governs it, so architecture and sprint planning can trace a story back to a design decision without re-reading the whole document.

| FR | Capability | Governed by |
|---|---|---|
| FR-1 | Browse the catalog | §2.5 · `BookCard` · §Search & Filtering Patterns |
| FR-2 | The five-second answer on a book page | §2.1 · §2.5 (four-tier hierarchy) · §Chosen Direction |
| FR-3 | Follow edition relationships | §2.5 · `EditionPassport` · Journey 2 |
| FR-4 | Look inside | §2.5 · `SummaryReader` (pdf.js, watermarked) |
| FR-5 | Visit author pages | `BookCard` · §Navigation Patterns · §PublishWithUs |
| FR-6 | Search with legal structure | §Search & Filtering Patterns · `SearchResultGroup` |
| FR-7 | Share links that unfurl cleanly | §2.5 (OG cards) · `Seal` · §Flow Optimization Principles |
| FR-8 | The Edition Archive | `EditionPassport` (superseded state) · Journey 2 |
| FR-9 | Clone to a new edition | Journey 5 · §Component Roadmap Phase 4 |
| FR-10 | Jacket pair + Scanner Bridge ingest | Journey 5 · `JacketPairViewer` · §Component Roadmap Phase 4 |
| FR-11 | Arabic-first RTL forms | §Form Patterns · §RTL development |
| FR-12 | Set stock states per edition | `StockChip` (three states) · §Feedback Patterns |
| FR-13 | Named staff accounts, TOTP-only, single manager flag — no RBAC | §Journey 5 · §Navigation Patterns (admin landmarks) |
| FR-14 | Migrate catalog data | §Journey 5 (clone carries authors/categories/dimensions) |
| FR-15 | Migrate media as jacket pairs + summaries | Journey 5 · `JacketPairViewer` (the jacket pair is the migrated form) |
| FR-16 | Preserve rankings (single-hop 301) | §2.5 (single-hop successor + canonical) · §Journey 2 |
| FR-17 | The cart (multi-item, no account) | `CartSheet` · §Journey 3 |
| FR-18 | One-screen checkout | §Component Roadmap Phase 3 · §Form Patterns |
| FR-19 | One Order Ledger | `OrderCard` · §Ledger organisation (step 10) |
| FR-20 | Three taps of truth | `OrderCard` · Journey 4 |
| FR-21 | Hear every order (parrot) | Journey 4 · §Feedback Patterns |
| FR-22 | Act on an order in one tap | `OrderCard` (tap-to-call) · Journey 4 |
| FR-23 | Returning customer history by phone | Journey 3 · §Journey Patterns (phone as identity) |
| FR-24 | Print the packing slip | §Print development |
| FR-25 | The Gulf welcome mat | §Component Roadmap Phase 5 |
| FR-26 | Restock Radar ("new since your last visit") | Journey 3 · §Component Roadmap Phase 5 |
| FR-27 | One-tap social post | §Component Roadmap Phase 4 (published-book action) |
| FR-28 | Stand QR posters | §Component Roadmap Phase 5 |
| FR-29 | Search inside the corpus | `SummaryReader` (page-anchored deep links) · §Component Roadmap Phase 5 |
| FR-30 | Publish-With-Us | `PublishWithUs` · §Component Roadmap Phase 5 |
| FR-31 | Ad campaigns on the what's-new shelf | `WhatsNewShelf` (per-campaign URLs) · §Component Roadmap Phase 5 |
| FR-32 | The what's-new shelf | `WhatsNewShelf` · Journey 3 · §Empty & Loading States |

**Non-functional requirements governed by this specification:**

| NFR | Governed by |
|---|---|
| NFR-1 | §Performance regression (Lighthouse CI ≥ 90) |
| NFR-2 | §Performance regression (≤ 1 MB first view) · §Responsive development |
| NFR-3 | §Performance regression (LCP ≤ 2.5 s) · §Responsive development |
| NFR-8 | `SummaryReader` · Journey 5 (watermarking at ingest, before storage) |
| NFR-10 | `DescriptionPanel` sanitiser · §Accessibility development (XSS fixture test) |
| NFR-11 | Journey 4 (all three channels fire on creation) · §Feedback Patterns (the Ledger, not the sound, is the source of truth) · §Journey Patterns (the parrot, the flag) |
| NFR-12 | Journey 5 (≤ 5 minutes) · `OrderQuickAddRow` (≤ 30 seconds) |
| NFR-13 | The Zero-Nephew principle throughout · Journey 5 |
| NFR-14 | §Accessibility Strategy (WCAG 2.1 AA) · §Testing Strategy (Arabic screen-reader pass) |
| NFR-15 | §Testing Strategy (three reference devices, browser matrix) |
| NFR-16 | §2.5 (prerendered, all fields in the initial HTML) |
| NFR-17 | §Form Patterns (the checkout asks only for name, phone, city, note) · §Flow Optimization Principles (no step of friction per journey) · `OrderCard` (one-action customer data deletion) |
| NFR-18 | §RTL development · every component ships an Arabic string table |

**Not governed by this specification (no UX surface — backend/operations):** NFR-4 (server response time) · NFR-5 (search latency) · NFR-6 (uptime) · NFR-7 (backups and restore) · NFR-9 (TLS). These belong to the architecture and operations phases.

**Design requirements governed by this specification:**

| DR | Governed by |
|---|---|
| DR-1 | `SummaryReader` (the moat as a feature, never a download) |
| DR-4 | §Feedback Patterns (the order confirmation states a human will call) · §Journey Patterns (request-not-purchase) |
| DR-5 | §RTL development · §Typography System (multilingual handling) |

---

## Executive Summary

### Project Vision

dalfk-ng rewrites Dar Al Afak's 2019-era digital storefront — a dynamic
Django 2.0 + jQuery site whose public face is a passive vitrine: it lists
the catalog but cannot take an order, answer trust questions, or surface
the assets that make the business unique — into a mobile-first, RTL-first
catalog and order-request platform. The UX premise is radical restraint:
no payment, no accounts, no onboarding — ever. The new site answers on the
page what today costs a phone call (which edition is current, is it in
stock, who publishes it), lets the order close in the channel Moroccan
business already runs on (phone/WhatsApp), and carries itself with Modern
Arabic Dignity: scholarly typography and full RTL as brand identity, fast
on weak 3G. Edition trust is the moat, WhatsApp is the connective tissue,
and dignity is the look.

The brand direction follows the Dar Al Afak seal (logo_daralafak.png):
deep maroon-burgundy (#BE1348 — the value sampled pixel-by-pixel from the
seal) on white paper with light-gray framing, Arabic calligraphy as the
voice of the mark, and a dignified Naskh-character reading face for UI
text. The oval seal itself becomes a design motif: the Edition Passport
borrows its "official stamp" language to mark edition currency — trust
you can see.

### Target Users

- **Youssef, the law student** (Rabat, 23:10, weak 3G, arrives from Google or
  a class-group WhatsApp share): needs "what is this and can I get it" above
  the fold in five seconds, a watermarked "look inside" to judge the book
  before a 90-minute bus ride, and links that unfurl beautifully when shared
  back to the group.
- **Maître Benkirane, the attorney** (Casablanca, 15 minutes between
  meetings): edition truth without a phone call — edition number, print date,
  supersedes/superseded-by links — plus search grouped by legal structure.
- **Haj Larbi, the provincial bookshop owner** (Oujda, restocks twice a
  month, deliberately account-less): restock planning built on honest stock
  states, one-tap successor links, and a dated "what's new" surface.
- **The shop team** (boss, Chafika, Mohcine — three non-technical people, plus the uncle as family hands on the accounts — he holds the manager flag):
  an admin that gets a new edition live in under 5 minutes (clone → jacket
  pair → scan → publish) and an Order Ledger where every order is seen,
  heard, and acted on with three taps of truth. Every admin screen is judged
  by the Zero-Nephew metric.
- **Law professors & trainee authors:** dignified shareable author pages and
  a Publish-With-Us path with WhatsApp inquiry.
- **Gulf buyers (GCC):** a welcome mat that finally says how to order from
  abroad.

Universal property: **no onboarding, ever** — the phone number is the only
returning-customer identity.

### Key Design Challenges

1. **The five-second answer is a hard layout contract.** FR-2 + §7 mandate
   nine elements above the fold at 360×640 — title, cover, author(s),
   edition number, print date, stock state, fixed retail price, publisher
   attribution ("Édité par" vs "Distribué pour"), and the order path — with
   a complete first view in ≤ 1 MB. The legacy page already shows price,
   year, and pages; the design must compose the full nine into hierarchy,
   not negotiate the list.
2. **Dignity within a brutal performance budget.** Best-in-class Arabic
   scholarly typography must ship inside NFR-1/2/3 (Lighthouse ≥ 90, ≤ 1 MB
   first view, LCP ≤ 2.5 s) on a 2016-era Android. The legacy hero (a
   blurred full-bleed photo behind a 9-field search form) is the pattern to
   retire; typographic hierarchy must do the work heavy imagery usually
   does.
3. **Trust signaling without e-commerce ceremony.** Order surfaces must
   communicate "we confirm by phone/WhatsApp" (DR-4 — a request, not instant
   fulfillment) and never imply payment or accounts, while honest stock
   states and edition currency carry the trust story at a glance. The legacy
   site shows the raw material (a "الطبع الأخير" pill, price badges) but no
   stock truth and no edition relationships.
4. **Two audiences, one design system.** Public visitors on cracked Androids
   vs. a small staff replacing a raw 9-model Django admin (~5 legacy
   accounts) with a named-account, big-target, low-ceremony workspace
   (each person signs in as themselves — TOTP-only): 30-second order
   entry, one-tap state changes, zero dashboards.
5. **RTL-first, Arabic-first, faithfully mixed.** Every form, picker, and
   layout is designed RTL-first, while mixed Arabic/French catalog metadata
   renders in its original language without corrupting either (DR-5,
   NFR-18) — the legacy cards truncate French titles mid-word; the new card
   must handle Arabic/French/Latin gracefully.
6. **"Look inside" without ceremony — or leakage.** The watermarked summary
   opens in ≤ 2 taps, feels like part of the page, and remains the only
   public artifact of the moat (DR-1). The legacy "تحميل الملف" link is the
   buried pattern FR-4 replaces.

### Design Opportunities

1. **The Edition Passport as signature object.** The legacy "الطبع الأخير"
   pill proves the concern exists; the Passport completes it — edition
   number, print date, supersedes/superseded-by links, archive line ("the
   code as it stood in 2019") — a trust widget no competitor has.
2. **Honest stock as a sales argument.** The three-state stock display with
   successor links turns silent non-delivery (today's invisible state) into
   the trust that wins restock orders.
3. **Brand continuity as redesign strategy.** Evolve the maroon identity
   (per the Dar Al Afak seal: #BE1348 on white, gray seal frame),
   breadcrumb habit, phone-in-header, and "إصدارات جديدة" shelf that
   regulars already know — a dignified relaunch, not a rebrand; SEO and
   muscle memory both survive.
4. **WhatsApp-native flows.** OG cards that unfurl with cover + Arabic title
   + author; one-screen checkout or a prefilled WhatsApp message; the site
   never fights WhatsApp — it swallows it into one ledger.
5. **Author pages that honor authors.** From anonymous silhouettes and
   Latin-script names to dignified Arabic-first pages with photo, bio, and
   works — the ego surface that turns professors into ambassadors.
6. **Zero-Nephew admin as competitive advantage.** Clone-to-edition,
   jacket-pair capture on the office phone, Scanner Bridge drop-zone: the
   admin's interaction design is itself a moat-keeper.

## Core User Experience

### Defining Experience

The core loop is the deep-linked book page: a visitor arrives from Google,
a WhatsApp share, or a QR poster with a specific book in mind; within five
seconds — above the fold, on a 360×640 phone over weak 3G — the page
answers "what is this, which edition is it, is it available, what does it
cost, who publishes it, and how do I get it." One tap opens the watermarked
summary ("look inside"); one tap adds the book to the cart and keeps
browsing — visitors can gather multiple titles (the code and its
commentary; a bookshop's restock list) before checking out. Checkout
(Release 2) is one screen — name, phone, city, note — or a prefilled
WhatsApp message carrying the computed total of the whole cart; the order
then becomes a human conversation — staff call or WhatsApp back the same
working day. (In Release 1, before the cart exists, the order path is the
phone number and WhatsApp — the same human close.) For the shop team, the
mirror-image core loop is the Order Card: an order lands, the parrot
announces it, and three taps of truth (contacted → prepared → done/
cancelled) close it. If we nail the five-second book page and the three-tap
order, everything else follows.

### Platform Strategy

Web only — no native apps. Public site and admin are responsive,
touch-first, RTL-first; the reference viewport is 360×640 (a 2016-era
Android) and every public page is fully functional there on weak 3G: a
complete first view in ≤ 1 MB compressed, LCP ≤ 2.5 s under throttling.

- **Progressive enhancement as a hard rule:** all public routes are
  prerendered/SSR — full content (title, cover, stock, edition fields)
  present with JavaScript disabled; crawlers and weak browsers are
  first-class users, not edge cases.
- **Browser matrix:** Android 6+ Chrome, iOS 12+ Safari, latest two of
  desktop Chrome/Firefox/Safari/Edge; verified manually on three reference
  devices per release.
- **Device capabilities worth using:** `tel:` and `wa.me` intents (order
  path, tap-to-act Order Card, Gulf/Publish-With-Us inquiries); camera
  capture in the admin for jacket-pair covers on the office phone; a print
  stylesheet for the packing slip; OpenGraph/Twitter meta for chat unfurls.
- **The shop tablet is a primary platform, not an afterthought:** the Order
  Ledger is designed for a tablet on a busy counter — sound, big targets,
  one-tap actions.
- **No offline mode:** connections are weak but present; the answer to weak
  networks is lightness (prerendered, small), not offline sync.

### Effortless Interactions

- **Edition currency, zero interpretation:** supersedes/superseded-by as
  one-tap links; a visible non-current badge and dated archive line on
  superseded pages; an out-of-print page always offers its successor. No
  visitor ever has to wonder which edition is current.
- **Look inside in ≤ 2 taps:** the watermarked summary opens as part of the
  page experience — no download wall, no extra apps, no "attachment"
  language.
- **Ordering without ceremony:** no sign-up anywhere; the cart is a light
  client-side tray — add from any book card or page in one tap, adjust or
  remove inline, running total from fixed per-book prices, survives page
  reloads, works on a 2016-era Android (FR-17). Checkout (FR-18) is one
  screen (name, phone, city, note) or a prefilled WhatsApp message carrying
  the whole cart and its computed total; returning customers are recognized
  by phone number with zero account machinery. Browsing never requires the
  cart, and the cart never demands an account.
- **Sharing as a default:** every book and author link unfurls in chat with
  cover + Arabic title + author — the share card is designed as carefully
  as the page.
- **"What's new" without logging in:** the what's-new shelf (R1) and Restock
  Radar (R3) surface changes for anonymous visitors automatically.
- **For staff, effort budgets are the spec:** a WhatsApp/phone order entered
  in ≤ 30 seconds; a customer deletion request in one action; a new edition
  clone → publish in < 5 minutes; any order uncontacted for 4 working hours
  flags itself.

### Critical Success Moments

1. **The first five seconds (J-1):** Youssef on 3G at 23:10 sees the full
   answer above the fold. Fail here and every other feature is invisible.
2. **The successor tap (J-2):** Maître Benkirane reads "superseded by the
   2024 edition →" and lands on the current edition without a phone call —
   the owner's proxy metric falls.
3. **The unfurl (J-1):** the link pasted into a class group shows cover +
   Arabic title + author; the share looks as dignified as the site.
4. **The human close (J-3/J-5):** an order request becomes a same-day phone
   or WhatsApp conversation — the customer hears a person, and the three
   taps of truth leave zero lost orders.
5. **The five-minute edition (J-4):** Chafika clones, shoots, drops the
   scan, publishes — before the printer's boxes are fully unpacked.
6. **The surviving Google click (J-9):** a legacy URL lands on the right
   book page, single hop, rankings intact.

**Make-or-break failure modes:** a page that implies payment or instant
fulfillment (DR-4 violation); an out-of-print book that dead-ends; a
look-inside behind a download wall; an order that never reaches the ledger;
a legacy URL that 404s after cutover.

### Experience Principles

1. **The five-second answer.** Every deep-linked page answers "what is this
   and can I get it" above the fold, fast on 3G — the layout contract is
   the constitution of the book page.
2. **Truth on the page.** Edition currency, stock, price, and attribution
   are shown honestly and specifically; a dead end is never shown without a
   way forward one tap away.
3. **No ceremony.** No accounts, no sign-up, no steps between intent and
   action; every added step must beat the phone call it replaces.
4. **Swallow WhatsApp, don't fight it.** The site feeds the channel Morocco
   already runs on — beautiful unfurls, prefilled messages, tap-to-chat —
   and quietly records everything in one ledger.
5. **Dignity is performance.** Scholarly Arabic typography that arrives in
   ≤ 1 MB on a cracked 2016 Android; speed is part of the aesthetic, not a
   metric beside it.
6. **The staff is a user, too.** Design the admin for a tablet in a busy
   shop: sound that announces an order, targets big enough for hurry,
   three taps to done, zero developer vocabulary.

## Desired Emotional Response

### Primary Emotional Goals

**Primary: quiet confidence — the certainty of knowing.** The site's one
emotional job is to replace "let me call and ask" with "I can see it." The
visitor knows which edition is current, whether it exists in stock, what it
costs, and exactly how the order will proceed — before doubt arrives.

Supporting feelings, per person:

- **Youssef — relief, then pride.** Relief when the answer lands in seconds
  on 3G; pride when the link he shares unfurls in the class group looking
  as serious as the publisher it comes from.
- **Maître Benkirane — professional respect.** The site speaks his language
  — editions, print dates, codes, commentaries, doctrine — and treats him
  as someone who doesn't need hand-holding, just truth.
- **Haj Larbi — trust.** He plans money on stock states that never lie;
  he feels served as a partner, not processed as an "account."
- **The shop team — calm control and earned pride.** The parrot means
  nothing slips; orders close in three taps; a new edition is live before
  the printer's boxes are unpacked — and nobody had to call anyone's nephew.
- **Authors — visibility and pride of craft.** Their page is something they
  choose to put in their email signature.

### Emotional Journey Mapping

- **Discovery (Google / WhatsApp share):** competence at first glance — the
  unfurl card looks like a serious publisher's card.
- **First five seconds on a book page:** relief and certainty; the page
  answers before skepticism forms.
- **Look inside:** the intimacy of leafing through a book on the shop's
  shelf — from a phone, at any hour, without a bus ride.
- **Order request:** ease, then honest reassurance — the page says plainly
  "we confirm by phone/WhatsApp"; no false click-to-buy euphoria, no
  post-click anxiety about what just happened.
- **The wait:** anticipation, not anxiety — because the promise ("same-day
  human contact") was explicit, the wait reads as care, not neglect.
- **After the human close:** satisfaction and loyalty — Moroccan business
  ritual, respected, not replaced by a robot.
- **Returning (Haj Larbi, R3):** the quiet pleasure of being remembered
  without an account — "new since your last visit."
- **Something goes wrong (out of print, empty search):** the feeling of a
  knowledgeable bookseller, not a broken machine — honest disappointment
  with a way forward one tap away ("superseded by the 2024 edition →";
  the empty state echoes the query and offers three categories).

Emotion to avoid everywhere: **the condescension of generic e-commerce** —
sign-up walls, fake urgency, payment pretense, LTR layouts holding Arabic
like an afterthought.

### Micro-Emotions

- **Confidence vs. confusion** → the Edition Passport decides this one:
  edition number, print date, supersedes links, non-current badges — or a
  page where "3rd edition" and "4th edition" are indistinguishable rows.
- **Trust vs. skepticism** → honest three-state stock, visible shop phone
  in the header, "we confirm by phone/WhatsApp" framing. Skepticism is the
  default state of buyers burned by silent non-delivery; only truth moves it.
- **Accomplishment vs. frustration (staff)** → clone-to-edition in five
  minutes; a WhatsApp order entered in 30 seconds; three taps to done.
  Frustration is the Django admin they're escaping; accomplishment is the
  Zero-Nephew morning.
- **Respect vs. condescension** → Arabic-first everything, RTL forms that
  feel native, French catalog metadata rendered faithfully — never
  transliterated, never truncated mid-word like the legacy cards.
- **Calm vs. anxiety (staff)** → the parrot announces every order across
  three channels; uncontacted orders flag themselves at 4 working hours;
  nothing depends on memory.

### Design Implications

- **Certainty → Passport block above the fold,** seal-stamp motif on the
  current edition, one-tap successor links, dated archive lines.
- **Trust → truth over persuasion:** no urgency patterns, no countdowns,
  no "X people are viewing"; the order button says request, the
  confirmation path says human.
- **Respect → typography as hospitality:** dignified Arabic reading face,
  correct RTL mirroring, French titles kept whole and in their own
  direction — the page never makes the reader work around the layout.
- **Pride → designed share surfaces:** OG cards and author pages treated as
  first-class visual products, because sharing is distribution and ego is
  the marketing engine.
- **Calm (staff) → sound + sight + one-tap motion:** the parrot, the flag
  on stale orders, tap-to-call, three taps of truth, a ledger that fits on
  a counter tablet.
- **Delight, used sparingly →** the what's-new shelf as the shop's new-
  arrivals table; the seal stamp; nothing that costs kilobytes.

### Emotional Design Principles

1. **Certainty before delight.** No animation or flourish outranks the
   five-second answer.
2. **Speak like the knowledgeable bookseller.** Warm, precise, honest —
   never salesy, never bureaucratic.
3. **Honesty over persuasion.** The site asks for a conversation; it never
   simulates a transaction it can't complete.
4. **Dignity is the brand emotion.** Every pixel argues that Arabic legal
   publishing deserves beautiful software.
5. **Nothing slips, so nobody frets.** Staff calm is a designed outcome
   (sound, flags, taps), not a personality trait.

## UX Pattern Analysis & Inspiration

### Inspiring Products Analysis

**WhatsApp — the audience's native habitat.** Youssef, Maître Benkirane,
Haj Larbi, and the shop team all live in it; it is the product every other
product here is measured against. What it does well: zero onboarding (a
phone number is an account); the reply/action is always one tap away;
message states (sent → delivered → read) give instant certainty that the
world received you; it works beautifully on the weakest devices; sharing is
the core gesture, not a feature. dalfk-ng's order pipeline deliberately
mirrors this grammar: request sent → contacted → prepared → done is the
Order Card's "read receipt," and the prefilled WhatsApp message makes the
order land *inside* the app the shop already watches.

**Google Search — the front door.** Most arrivals come as deep links from
Google. Google's discipline: answer above the fold, zero decoration before
the answer, grouped results (knowledge panel + results), and an empty state
that helps you reformulate instead of scolding you. The five-second answer
and the legal-structure grouping (the code, its commentaries, related
doctrine) are direct adaptations: the book page should feel like the
*definitive* result for that book, and search results should look like
someone who knows law organized them.

**Scholarly publisher sites (Phaidon / Taschen pattern; Arabic Wikipedia
as the low-bandwidth benchmark).** Editorial dignity online = the cover as
hero, generous typographic hierarchy, grid discipline, and text that
arrives fast and reads beautifully without a single heavy asset. Arabic
Wikipedia proves that text-first Arabic scholarship can be fast, legible,
and dignified on any device — the exact register (not luxury-retail
gloss) this storefront should hold.

### Transferable UX Patterns

**Navigation patterns:**
- **WhatsApp's persistent bottom-logic** → on mobile, the primary action
  lives in a thumb-zone bar (order/request path on the book page; on the
  staff Order Card, the next tap of truth). Navigation stays top and quiet,
  like the legacy site's five-item nav — keep that restraint.
- **Google's breadcrumb + grouped results** → keep the legacy pink
  breadcrumb habit (continuity), and group search results by legal
  structure with labeled sections rather than a flat ranked list.
- **The newsstand "new arrivals table"** → the what's-new shelf as a dated,
  browsable surface on the home page — pattern users already know from
  إصدارات جديدة, formalized (FR-32).

**Interaction patterns:**
- **WhatsApp message-state grammar** → three taps of truth with timestamps
  and a visual flag at 4 working hours; state never depends on memory.
- **Tap-to-chat with prefilled context** → every order/inquiry path opens
  WhatsApp (or the web form) already carrying what the shop needs: cart,
  total, book title, campaign tag.
- **One-screen capture (office-phone camera)** → jacket-pair capture inside
  the admin, like adding a photo to a chat: point, confirm, done.
- **Google's honest empty state** → echo the query, offer three categories
  and a browse CTA (FR-6).

**Visual patterns:**
- **Cover-as-hero editorial cards** → the legacy card already leads with
  the cover; keep it, fix truncation, add stock + edition chips.
- **Seal/stamp motif from the logo** → edition-currency UI ("الطبع الأخير")
  borrows the oval-seal language of the Dar Al Afak mark.
- **Maroon-on-paper continuity** → evolve the legacy palette (per the seal)
  instead of rebranding; dignity through typography and spacing, not
  decoration.

### Anti-Patterns to Avoid

- **E-commerce theater:** fake urgency, countdown timers, "X people are
  viewing," star-rating clutter — incompatible with honesty-as-trust and
  with DR-4's request-not-commitment framing.
- **Account walls and cart nagging:** no "sign in to continue," no
  interstitials between a book and its order path; the cart is a tray, not
  a room.
- **The 9-field search form as a hero** (legacy pattern): intimidating,
  unused, and it pushes the actual catalog below the fold.
- **Attachment-language for the moat:** "تحميل الملف" as a bare link buries
  the summary; look-inside is a feature, not a download.
- **Dashboard cosplay in the admin:** charts, widgets, and RBAC trees for a
  three-person shop; the legacy Django model-list admin is the failure mode
  in the other direction (raw CRUD ceremony).
- **LTR assumptions and mid-word truncation** of French titles — the legacy
  card bug that breaks DR-5's faithful-rendering duty.

### Design Inspiration Strategy

**Adopt outright:**
- WhatsApp's state grammar (Order Card), tap-to-chat, phone-as-identity.
- Google's answer-first discipline and grouped, labeled results.
- Arabic Wikipedia's text-first speed as the performance aesthetic.

**Adapt to context:**
- Publisher editorial grids (Phaidon/Taschen) → simplified to a 2-up mobile
  card grid at 360×640 with the nine FR-2 fields composed into hierarchy.
- The legacy site's own patterns (breadcrumbs, header phone, إصدارات جديدة,
  الطبع الأخير pill) → retained and elevated rather than redesigned away —
  continuity is a feature for returning regulars and Google alike.

**Avoid:**
- E-commerce theater, account walls, dashboard cosplay, hero search forms,
  download-wall moats — each conflicts with a core principle (honesty, no
  ceremony, Zero-Nephew, five-second answer, protected-but-usable corpus).

The synthesis: **a WhatsApp-shaped order experience wearing a scholarly
publisher's clothes, entering through Google's front door.**

## Design System Foundation

### 1.1 Design System Choice

**A themeable hybrid: Tailwind CSS for layout and spacing + headless accessible primitives (React Aria / Radix) for behavior + a custom Dar Al Afak token and component layer for everything visible.**

The split is deliberate and is the whole point of the choice:

| Layer | Tool | Owns |
|---|---|---|
| Structure & styling | Tailwind CSS (purged, utility-first) | layout, spacing, typography scale, responsive rules — zero runtime JS |
| Behavior & accessibility | Headless primitives (React Aria / Radix) | focus management, keyboard semantics, ARIA, RTL mirroring, overlays, menus, dialogs |
| Visual identity | Dar Al Afak tokens & custom components | color, type, seal motif, every signature object |

We are **not** adopting a styled component library's look. We borrow their behavior and write our own surfaces. Every pixel a visitor sees is Dar Al Afak's — no Material's rounded geometry, no Ant's density, no generic e-commerce vocabulary.

**Stack alignment:** Tailwind and headless primitives are both SSR-first and hydration-light, matching the PRD's binding stack (prerendered/SSR React + FastAPI + SQLite) and NFR-16's no-JS crawl requirement. A headless primitive renders its markup on the server; only its behavior ships client-side.

### Rationale for Selection

**1. Uniqueness is constitutional, but accessibility is not negotiable.**
The brief puts dignity in the look; NFR-14 requires WCAG 2.1 AA plus a manual Arabic screen-reader pass. A fully custom system satisfies the first and assigns the second to us — hand-rolled focus traps, `aria-*` wiring, and RTL mirroring are exactly where a hand-built system fails an AA audit. The hybrid separates the two: identity from us, correctness from proven code.

**2. Performance is part of the aesthetic, not a metric beside it.**
NFR-2 caps a complete first view at ≤ 1 MB compressed; NFR-3 caps LCP at 2.5 s under mobile throttling; NFR-1 demands Lighthouse ≥ 90 on a 2016-era Android. Tailwind compiles to a purged stylesheet containing only the classes used — typically 15–40 KB for a site of this size, with no framework runtime. Established systems (Material, Ant) ship large runtime JS and CSS payloads that fight this budget directly.

**3. RTL and Arabic-first are the default, not a patch.**
React Aria and Radix ship correct `dir="rtl"` behavior, focus-order mirroring, and screen-reader semantics. DR-5 and NFR-18 make faithful mixed Arabic/French rendering a duty; LTR-first libraries treat that as a retrofit. Headless primitives let RTL be the default posture.

**4. The signature objects need to be custom anyway.**
The Edition Passport, the three-state stock chip, the Order Card, and the FR-32 what's-new shelf are not variations of a stock component — they are new objects with no equivalent in any library. The hybrid makes them first-class custom components instead of fighting a library's slot system.

**5. Small-team maintainability and the Zero-Nephew ethos.**
Tokens do the repetitive work; primitives absorb keyboard/ARIA/RTL correctness so it isn't re-solved per screen. The admin's judgment is that a new edition goes live in under 5 minutes (NFR-12) — the design system must not be the thing that slows the shop team down.

### Implementation Approach

**Token layer (source of truth).** A single token file defines the whole visual language: the maroon scale derived from the Dar Al Afak seal (primary #BE1348, the sampled authoritative value), paper white, the light-gray seal frame, ink grays, plus semantic tokens for the three stock states and the two attribution kinds ("Édité par" vs "Distribué pour"). Tokens map to Tailwind theme keys, so a component never hard-codes a hex value. Typography tokens define the Arabic Naskh reading face and its size/leading scale, with a Latin companion for French catalog metadata, kept on its own line and never truncated mid-word (DR-5 / NFR-18).

**Primitives layer.** React Aria for form controls, comboboxes, and date/interaction semantics; Radix for overlays (dialog, drawer, dropdown, tooltip, toast) and the cart tray. Both are used unstyled — Radix gives structure and keyboard behavior, our classes give the look.

**Component layer — the Dar Al Afak kit.** A short, named list of custom components:
- **Edition Passport** — the seal-stamp block: edition number, print date, supersedes/superseded-by links, non-current badge, dated archive line
- **StockChip** — three honest states (متوفر / متوفر طلبًا / نفدت), never ambiguous, always with a next step attached
- **OrderCard** — staff-side, WhatsApp state grammar: request sent → contacted → prepared → done, with the 4-working-hour stale flag
- **BookCard** — cover-as-hero card for catalog and shelf grids; carries stock + edition chips, fixes the legacy mid-word French truncation
- **AttributionLine** — the "Édité par Dar Al Afak" vs "Distribué pour [X]" distinction, a legal-fact component not a text field
- **WhatsNewShelf** — the FR-32 surface: dated entries, newest first, bounded to 30 days, each showing the book's current honest stock state
- **Seal** — the oval stamp motif rendered from `logo_daralafak.png`, used for edition-currency marks, favicons, and OG cards

**Layout & performance rules.** No component library CSS at all — only Tailwind utilities and our own layer. Above-fold imagery is responsive, width-constrained, and sized to the 360×640 reference viewport; fonts are subset to Arabic (and Latin) ranges and loaded with `font-display: swap`; no icon font (inline SVG or a small sprite); the cart tray hydrates lazily and never blocks first paint. The book page's nine FR-2 elements compose into one vertical hierarchy that fits 640 px of height with no scroll.

**RTL as a build invariant.** The document is `lang="ar" dir="rtl"`; logical properties (`ms-`/`me-`, `ps-`/`pe-`, `text-start`) replace physical ones so no component carries a hardcoded left/right. French metadata is rendered with `dir="ltr"` on its own element — the faithful rendering DR-5 demands.

### Customization Strategy

**Theming by tokens, not by override.** There is exactly one place a Dar Al Afak visual decision can live: the token file. Components read tokens; they never branch on brand. A change of maroon, a change of the Arabic reading face, or a new stock-state color is a token edit, not a component audit.

**Brand continuity, evolved — not replaced.** The legacy maroon, the pink breadcrumb habit, the phone-in-header, the "إصدارات جديدة" shelf, and the "الطبع الأخير" pill survive as tokens and components. Regulars and Google keep their muscle memory and their rankings; only the craft around them changes. The seal's oval stamp language becomes the Edition Passport's visual vocabulary, so the trust widget wears the publisher's own mark.

**Extension is additive, not invasive.** New needs arrive as new primitives and new components in the kit — never as patches to a third-party library's internals. This keeps the codebase inspectable and keeps the owner's server maintainable without a framework expert (NFR-13, Zero-Nephew).

**Cost we are consciously accepting.** The hybrid means we author the token layer and the custom components ourselves rather than receiving styled ones — more upfront work than adopting Material outright, and a moderate learning curve for whoever builds it. The trade is deliberate: the alternative is either a generic look (contradicting the brief) or hand-built accessibility (contradicting NFR-14).

**Guardrails.**
- Accessibility is never "later": primitives inherit AA behavior; custom components are audited against NFR-14 in the same release as the feature
- Performance is a review gate, not an afterthought: every new component is measured against the ≤ 1 MB first-view and LCP ≤ 2.5 s budgets before merge
- RTL regressions are bugs: no physical-direction utilities in review checklists
- Every component ships with an Arabic string table (NFR-18), never an inline literal

## 2. Core User Experience

### 2.1 Defining Experience

**The defining experience is the five-second answer — a deep-linked book page that resolves "what is this, which edition is it, is it available, what does it cost, who publishes it, and how do I get it" without scrolling, without a phone call, and on a cracked 2016-era Android over 3G.**

This is the interaction a visitor would describe to a friend, and it is the one that decides the business. When Maître Benkirane says *"the site told me the 2024 edition is the current one, so I didn't have to call,"* that sentence is the product.

The interaction has two halves that must land simultaneously:

- **The shop answer** (for the majority, who arrive thinking like shoppers): *here is the book, here is the cover, here is the price, it is in stock, and here is how to get it.*
- **The legal answer** (for the attorney and the law student, who arrive thinking in editions): *this is the third edition, printed in 2019, and here is what supersedes it.*

The defining failure is one of the two arriving without the other: a shopper-only page is a generic store, and an edition-only page is a database that a law student must learn. The page succeeds only when a shopper gets their answer in two seconds **and** the edition truth is present, legible, and one tap from a legal reader's next question — without ever becoming an obstacle for the first.

Everything else in the product is downstream of this moment:

- The Edition Passport exists to make the legal answer part of the five-second view, not a tab
- The honest stock states exist because "is it available" is half the question
- The attribution line exists because "who publishes it" is a legal fact, not marketing
- The WhatsApp-shaped order exists because "how do I get it" must be answerable with an action
- The jacket-pair viewer and the summary reader exist because *judging the book before buying it* is the emotional core of the visit
- The legacy patterns retained (breadcrumb, header phone, "إصدارات جديدة") exist because arriving from Google or a class-group share must feel continuous, not like a new website

### 2.2 User Mental Model

**Primary mental model: the shopper's.** Most visitors — Youssef, a first-time customer from a class-group link, a customer who has never bought from Dar Al Afak — arrive with a shop question, not a legal one. *Show me the book. Is it there? How much? Can I have it?* This model comes from every commerce site they have ever used, and it is correct; we should meet it instantly rather than re-teach it.

**Secondary mental model: the reference reader's.** Maître Benkirane and the law professors arrive already thinking in editions and codes. Their question is *which edition is this, and what does it supersede?* They will accept a denser answer and will look for it deliberately — but they arrive through the same door as everyone else.

**The third mental model — the one that doesn't exist yet — is the returning restocker's.** Haj Larbi restocks twice a month and wants to know *what changed since last time?* Today he has no way to ask; the site cannot answer. The FR-32 shelf and (in R3) the Restock Radar create this model from nothing. This is where the product can delight a genuine repeat customer without an account — the quiet pleasure of being remembered by the shop, not by a database.

**A fourth, storefront-specific model: the browser's.** A visitor who has seen the book's cover on WhatsApp, or on the shop counter, or in a class-group photo, arrives expecting to *recognize* the physical object — front cover, spine, back cover, the jacket as it sits on a shelf. "Is this the same book?" is a question the page must answer with pictures before it answers with metadata. The legacy already respects this by using jacket-pair images; we elevate it into an explicit, tappable inspection surface.

**Where visitors will be confused — and what we must design against:**

| Confusion | Source | Our answer |
|---|---|---|
| "Which edition am I looking at?" | The legacy page shows a bare year ("2026") with no edition number, so two editions of the same code look identical | Edition number and print date are in the five-second view, in the same line as the title, with a seal-stamp mark on the current one |
| "Is it the current one?" | Legacy has only a "الطبع الأخير" pill, no relationship to a successor | The Passport names the successor with a working one-tap link; a superseded page shows a non-current badge and a dated archive line |
| "Is it in stock?" | Legacy has **no stock state at all** — silent non-delivery is the norm | Three honest states, always shown, never a spinner, never a vague "available on request" |
| "Who actually publishes this?" | Legacy mixes "Édité par" and "Distribué pour" in free text fields | A dedicated attribution component that distinguishes the two, because for a legal code it is not a detail |
| "Is this the same book I saw?" | Legacy shows one flat image; the visitor cannot inspect or zoom | A tappable jacket-pair viewer: front, back, and any additional shots, zoomable, opened in one tap |
| "What's actually inside it?" | Legacy buries "تحميل الملف" as a small link under the summary text | A first-class "look inside" action in the thumb bar, opening the watermarked summary in an in-page reader — never a download link |
| "What does this book say about itself?" | The legacy description is real publisher copy, but it sits in an unstyled bordered panel below everything else | The same copy, kept whole and formatted, in a properly typeset RTL panel directly under the header — sanitized, scoped, and part of the page's structure |
| "How do I order?" | Legacy has a phone number in the header and no page-level path | An order action on the page itself, in the thumb zone, that says *request* — with the phone number visible as the fallback |

**The shortcut we must not take:** assuming a visitor who knows law also wants a dense legal layout. The two models are served by the *same* first screen, with the shopper's answer in the visual lead and the edition truth one step deeper — present, legible, never in the way.

### 2.3 Success Criteria

**What makes a visitor say "this just works":**

- **Nothing needs scrolling.** All nine FR-2 elements are present at 360×640 — no "scroll down to see the price," no "the button is below the fold." The answer is complete in the first viewport, every time, for every book.
- **Nothing needs interpreting.** Edition currency, stock state, and attribution are stated, not implied. The visitor never has to work out whether this is the current edition or whether it can be delivered.
- **Nothing needs waiting.** No spinner before the price appears, no interstitial before the cover, no "loading availability." The page arrives complete because it is prerendered — the network is not in the critical path of comprehension.
- **Nothing needs a call.** The order path is present on the page, and the copy states plainly that a human confirms by phone/WhatsApp. There is no "call for details" dead end.
- **Nothing needs a guess.** The cover, the description, and the summary are all inspectable on the page — the visitor can judge the physical book without a bus ride, and without the page asking them to trust a title alone.

**Success indicators:**

1. **The five-second measurement (primary, ties to SC-1/NFR-2/NFR-3):** a field-by-field check on the 50 most-visited titles at 360×640 — all nine FR-2 elements above the fold, first view ≤ 1 MB, LCP ≤ 2.5 s under throttling. This is the pass/fail gate, not a feeling.
2. **The confidence signal (qualitative, from the success moments):** in usability sessions, the unprompted reaction is *"I know it's the latest one"* and *"I know they'll call me to confirm"* — stated without prompting. If visitors have to ask what a badge means, the badge has failed.
3. **The behavior signal (J-2's proxy):** the rate of incoming calls asking *which edition is current* falls toward zero. This is the owner's own measure, and the single best evidence that the defining experience works.
4. **The escape signal:** a visitor who reaches the end of the page without knowing whether to order, and scrolls looking for the phone number, is a failed five-second answer. Track scroll depth past the order action as a negative indicator.
5. **The inspection signal:** a measurable share of book-page sessions open the jacket-pair viewer or the summary reader. If almost nobody looks inside, the "judge before you ride" value is not being delivered — the moat is published but unused.

**What should happen automatically:** the edition relationships, the stock state, the attribution, and the price are computed and rendered server-side — never fetched after paint. The one-tap successor link resolves to the current edition in a single hop (also protecting SEO from the legacy 301 map). The share card (OG tags) is generated per book with cover, Arabic title, and author, so the unfurl needs no action from the visitor. The description's plain-text excerpt is derived server-side for the OG description — the rich-text field is never trusted to produce a meta description on its own.

**How fast should it feel:** the answer should be *legible* in five seconds, not merely delivered. Under 3G the page's first paint should already contain the title, the cover, and the price — the perceived speed is a typographic one (a clear hierarchy you can parse while the network is still working), which is exactly why the legacy's blurred full-bleed hero photo must go.

### 2.4 Novel UX Patterns

**The hybrid answer: an entirely familiar page frame, with a novel trust layer.** This is the deliberate balance we chose — nothing on the page requires teaching, but two objects on it exist in no competitor's storefront.

**Established patterns we adopt wholesale (no invention, no explanation needed):**
- **Cover-as-hero** — the cover is the largest element; the legacy card already does this correctly and regulars expect it
- **Title + author beneath the cover** — universal; the legacy hierarchy works
- **A single dominant action** in the thumb zone — the iOS/Android "add to cart" grammar, restyled for a *request*
- **Price shown plainly** — the legacy price badge (70,00 د.م.) is already familiar; we keep the format and fix the placement
- **Breadcrumb navigation** — retained from the legacy pink breadcrumb for continuity and SEO
- **A tappable image that opens a lightbox** — universal on retail and on Arabic publisher sites alike
- **Collapsible secondary sections** — related works, other editions

**Novel patterns — the trust layer, our own invention:**

1. **The Edition Passport.** A compact, seal-stamp-styled block that reads as an official record rather than metadata: edition number, print date, a "current edition" seal mark, the supersedes/superseded-by relationship as a working one-tap link, and — on a superseded page — a dated archive line (*"the code as it stood in 2019"*). No e-commerce site has this object, because no e-commerce site has editions. It is the moat made visible.

2. **The honest stock chip with an attached next step.** Three states that never lie, each always paired with what to do next: *متوفر* → order; *متوفر طلبًا* (on order) → "notify me"; *نفدت* (out of print) → "superseded by the 2024 edition →". The novelty is not the three states but the rule that **a dead end never appears alone** — the chip always carries a way forward.

3. **The seal-stamp currency mark.** The Dar Al Afak oval seal becomes a visual vocabulary for edition currency — the mark itself says "this is the publisher's official record of the current edition." It reuses the brand asset as a functional signal, and it appears in the Edition Passport, on favicons, and on OG share cards. Nothing to teach: people read seals.

4. **The attributed edition shelf (FR-32).** A dated, browsable "new arrivals table" that the shop already had as "إصدارات جديدة" — formalized into a first-class surface with dates, honest stock per entry, a 30-day window, and one-tap reach from catalog and category pages. Familiar shape, rigorous content.

5. **The full jacket, in the hand.** A book page that shows front *and* back cover as the legacy does, and then makes them inspectable — one tap, a full-screen viewer with zoom, no download, no gallery page. Combined with the description and the summary, the visitor can effectively hold the book before deciding. For a catalog whose competitors are one-line listings, this is the tactile difference.

**Why this balance:** a novel *frame* would cost us the five seconds — a visitor who must learn the page cannot answer it in five. A novel *layer* costs nothing in comprehension and is where the entire differentiation lives. The page teaches nothing; the Passport simply appears, legible, with an ordinary-looking link inside it.

### 2.5 Experience Mechanics

**The five-second answer, step by step.**

**1. Initiation — how the visitor arrives**
Deep link from Google, a WhatsApp share, a QR poster, or the FR-32 shelf. The URL is a single-hop canonical book URL (SEO-preserving, per the 301 map). The page is prerendered: title, cover, stock, and edition fields are in the initial HTML with JS disabled (NFR-16). **Nothing loads before the answer** — no hero image, no video, no cookie dialog, no search hero (the legacy's 9-field blurred-photo search form is retired).

**2. Interaction — what the visitor does**

At 360×640 the nine FR-2 elements compose into a **four-tier hierarchy**, fitting the viewport with no scroll:

| Tier | Elements | Content |
|---|---|---|
| **1 — Identity** (top) | Cover, title, author(s) | The jacket-pair image leads (front + back composed, as the legacy does); the Arabic title at full reading size; author(s) beneath, in Latin script kept whole when French. The whole image is one tap from the viewer. |
| **2 — Currency** | Edition number, print date, current/non-current mark | One line: *"الطبعة الثالثة — 2019"* + the seal stamp when current, a "غير محدّثة" badge + archive line when superseded |
| **3 — Facts** | Stock state, fixed retail price, publisher attribution | Stock chip and price side by side; attribution line beneath, distinguishing "صدر عن دار الأفق" from "نُشر لـ [X]" |
| **4 — Action** (fixed thumb bar) | The order path, plus look-inside | One primary action: *اطلبه الآن* / *اطلب هذا الكتاب*; one secondary: *انظر داخله* (look inside); the shop phone as fallback |

The **Edition Passport** block sits directly beneath tier 2 — visible without interaction, tappable to expand the full edition lineage.

**One tap, in order of likely intent:**
- *The cover* → **the jacket-pair viewer**: a full-screen overlay showing front cover, back cover, and any additional shots, each pinch-zoomable, swipable, with a counter (*"٢ / ٣"*) and a close control. Escape closes it; focus returns to the trigger. No download, no new page, no gallery route. On the catalog listing, the `BookCard` shows only the front cover — one image, cheap bytes.
- *Look inside* → the **summary reader**: the watermarked PDF opens in an in-page full-screen reader over the page (not a new tab, not a download link, not "تحميل الملف"). It opens at the first page, is watermarked per NFR-8, and closes back to exactly where the visitor was. The legacy's buried text link becomes a labelled action in the thumb bar; a second, quieter link to it sits at the end of the description, for readers who arrived to read rather than to buy.
- *Add to cart* → the book joins a light client-side tray (FR-17); the visitor keeps browsing and can gather several titles before checking out (FR-18, Release 2); the tray survives a reload and never demands an account.
- *Successor link* → one hop to the current edition (FR-3), or the successor offered directly on an out-of-print page.

**The description — the publisher's own words.**
Beneath the header tiers, in the page's normal flow, a **description panel**: a bordered card, as the legacy had it, but properly typeset — its own RTL type scale, generous measure (60–70 characters), correct line-height for Arabic, styled `<ul>`/`<ol>` with markers on the correct side, `<strong>` given real weight, and no clipped or mid-word-truncated French strings. It is **rich text from the Django admin WYSIWYG field**, which has three consequences the implementation must honour:
- It is **sanitized server-side on render** — an allow-list of tags and attributes (`p`, `ul`, `ol`, `li`, `strong`, `em`, `br`, `a[href]`), with `script`, `style`, `event handlers`, `iframe`, `object`, and inline `style` stripped. The output is scoped to a `.book-description` container so no rule can escape into the page.
- It is **never rendered unstyled** — the legacy's raw editor output is exactly the "unformatted paste" failure mode we are retiring.
- Its **plain-text excerpt is derived server-side** for the OG/meta description; the WYSIWYG value is never trusted to produce a meta tag on its own.

The description is below the fold on purpose — it cannot coexist with the nine FR-2 fields at 360×640, and the contract wins. But it is never hidden, never collapsed behind a toggle, and never truncated: it is the publisher's copy and the visitor gets all of it, at a deliberate scroll depth where reading is expected.

**3. Feedback — how the visitor knows it worked**
- **Above the fold:** everything is already true on arrival; the page does not announce its own correctness
- **Stock:** the chip is a static truth, not a spinner — the visitor never waits to learn whether it exists
- **Edition:** the seal mark and the badge make currency visible at a glance; the successor link's existence means the visitor never has to wonder which edition is current
- **Inspection:** the viewer and the reader both close back to the exact scroll position and focus state they opened from; the counter tells the visitor how many images remain; pinch-zoom never traps the page scroll
- **Order:** tapping the action confirms *immediately and honestly* — "طلبك أُرسل، سنتصل بك" with the phone number — never a fake success, never a payment step (DR-4)
- **Cart:** the tray shows the item count and running total computed from fixed per-book prices, visibly and instantly
- **Errors:** an out-of-print book is not a 404 — it is a page with a dated archive line and a one-tap successor; a dead end never appears without a way forward one tap away

**4. Completion — how the visitor knows they are done**
- They have the answer in the first viewport, and the copy has told them what happens next
- They have inspected the book — cover, back, description, summary — and have the phone number in hand; the order path was never a mystery
- They have either placed a request (a conversation, confirmed by phone/WhatsApp the same working day) or they have the phone number in hand
- **Sharing:** the link unfurls in chat with cover + Arabic title + author (FR-7) — sharing is the natural last action, not a hidden feature
- **Returning:** a later visit surfaces what's new (FR-32) and, in R3, "new since your last visit" (FR-26) — recognized by phone number, without an account

**The mirror loop, for the staff** — the same principle at the counter: an order lands, the parrot announces it, and the Order Card closes it in three taps of truth (*تم التواصل → تم التجهيز → تم*), with an uncontacted order flagging itself at 4 working hours. Same grammar, same honesty, opposite audience.

## Visual Design Foundation

### Color System

**The palette is sampled from the brand seal, not invented.** `logo_daralafak.png` was measured pixel-by-pixel: **`#BE1348`** occupies 50.4% of the mark (the crimson field), **`#FFFFFF`** 10.5% (calligraphy and paper), **`#E8E9EB`** 10.2% (the seal frame), **`#000000`** 21.0% (the calligraphic strokes). The legacy site's header gradient renders at this same vivid crimson — so `#BE1348` is both the mark and the continuity anchor. (This supersedes the ≈ #A02B4C approximation recorded in earlier steps; the sampled value is authoritative.)

**Brand scale — maroon (`brand`)**

| Token | Value | Use |
|---|---|---|
| `brand-50` | `#FCE9EF` | tinted chip backgrounds, shelf hover, "new" flags |
| `brand-100` | `#F8C9D8` | chip borders, subtle fills |
| `brand-300` | `#EE7FA6` | decorative only — never text on paper |
| `brand-500` | `#BE1348` | **the seal color** — primary CTA, header, seals, links |
| `brand-700` | `#9A1B3C` | CTA hover/active, maroon text needing more contrast (8.09:1) |
| `brand-900` | `#7A0F2E` | deep maroon for large fields and footer (10.85:1) |

**Neutrals — ink & paper (`ink`, `paper`)**

| Token | Value | Use |
|---|---|---|
| `paper` | `#FFFFFF` | page ground |
| `paper-tint` | `#F7F5F3` | section ground, description panel — a warm off-white, so the page reads as paper, not a screen |
| `frame` | `#E8E9EB` | **the seal-frame gray** — borders, dividers, card edges |
| `ink` | `#1A1A1A` | body text (17.40:1 — AAA) |
| `ink-muted` | `#4A4A4A` | secondary text, metadata (8.86:1 — AAA) |
| `ink-faint` | `#6B6B6B` | tertiary, timestamps (5.33:1 — AA) |

**Semantic tokens — these carry the product's honesty, so they are named for truth, not for color**

| Token | Value | Meaning |
|---|---|---|
| `stock-available` | `#0F6B3F` | متوفر — in stock (6.57:1) |
| `stock-on-order` | `#B45309` | متوفر طلبًا — on order (5.02:1) |
| `stock-out` | `#A31621` | نفدت — out of print (7.80:1) |
| `success` / `warning` / `danger` | `#0F6B3F` / `#B45309` / `#A31621` | order-state confirmations, stale-order flag, form errors |
| `focus` | `#1A1A1A` | focus ring — 2px, high contrast, never the brand color alone |

**Rules that make the palette honest:**
- **Color is never the only signal.** Every stock state carries its Arabic label; every state carries an icon. A visitor who cannot distinguish the hues still reads the truth (WCAG 1.4.1 — "use of color").
- **`frame` is decorative only.** At 1.21:1 it fails as a text or meaning-bearing contrast — it is a hairline for card edges, never a divider that carries meaning on its own.
- **The brand maroon never carries meaning alone.** It marks the CTA and the seal, but stock and edition states use the semantic scale — so "this is the current edition" is never confused with "click here to order."
- **No new hues.** Any color not derivable from this palette must be a token addition with a stated purpose — no ad-hoc hex in a component (this is the rule that makes the token file the single source of truth from step 6).

### Typography System

**Two Arabic faces and one Latin companion, self-hosted and subset.**

| Role | Face | Notes |
|---|---|---|
| **Reading / body** | **Noto Naskh Arabic** | The dignified reading face — a true Naskh with calligraphic character, matching the seal's voice. Open license, self-hostable, subsettable to Arabic ranges. Used for: book titles, description copy, author bios, the Edition Passport's records. |
| **UI / labels** | **Noto Sans Arabic** | Chosen for small sizes: chips, buttons, breadcrumbs, form labels, timestamps, the Order Card's state buttons. Naskh is beautiful but optically weak below ~16px; the sans carries the chrome so the Naskh stays precious. |
| **Latin companion** | **Source Serif 4** for French/European titles, **Source Sans 3** for Latin UI strings | Serif for French catalog titles so they read as scholarly publications rather than web copy; sans for Latin metadata, forms, and the ISBN/code rows. |

**Type scale** (mobile-first, rem-based, `1rem = 16px`)

| Token | Size / leading | Use |
|---|---|---|
| `display` | 30 / 42 | Book title on the book page — the only place this size appears |
| `h1` | 24 / 34 | Page title, shelf heading |
| `h2` | 20 / 30 | Section headings, Edition Passport title |
| `h3` | 17 / 28 | Card titles, sub-sections |
| `body` | 16 / 30 | Description, bios, long text — **1.875 leading** |
| `body-lg` | 18 / 34 | Lead paragraphs, the "shop answer" statement |
| `meta` | 14 / 24 | Edition line, print date, attribution, timestamps |
| `label` | 13 / 20 | chip labels, field labels (Sans, not Naskh) |
| `micro` | 12 / 18 | Counters, badges, legal fine print |

**Why the leading is so generous on body:** Arabic Naskh has tall ascenders, deep descenders, and diacritic marks that collide at tight leading. `body` at 16/30 is not generosity for its own sake — it is the minimum that keeps an Arabic line from looking broken. It also carries the "dignity" requirement: a legal publisher's copy should breathe.

**Multilingual handling (NFR-18 / DR-5):**
- Arabic is the document default: `<html lang="ar" dir="rtl">`
- French titles are rendered with `dir="ltr"` and `lang="fr"` on their own element, in Source Serif — **never transliterated, never truncated mid-word** (the legacy card bug, retired)
- Latin names (Benkirane, Larbi) stay Latin script
- `font-feature-settings` keeps Arabic ligatures on; the type scale never drops below 13px for Latin, where it stays legible at smaller sizes than Arabic does

**Performance rules for type (this is where a "dignity" budget usually blows up):**
- **Subset aggressively** — Arabic subset + Latin subset only; no Cyrillic, Greek, Vietnamese
- **`font-display: swap`** with a matched fallback stack so the first paint is never blocked
- **Self-hosted** on the same origin — no third-party font CDN request, no extra DNS/TLS handshake, no privacy leak
- **Preload the two weights actually used above the fold** (Naskh 400/700 for the title, Sans 400/600 for the CTA) — everything else loads on demand
- **Target: ≤ 45 KB for the above-fold font payload**, leaving headroom inside the ≤ 1 MB first-view budget

### Spacing & Layout Foundation

**4px base unit.** Chosen because the FR-2 contract is a *hard no-scroll* constraint at 360×640 with nine elements plus a cover — density is a functional requirement, not an aesthetic preference.

Scale: `1` = 4px · `2` = 8px · `3` = 12px · `4` = 16px · `6` = 24px · `8` = 32px · `12` = 48px · `16` = 64px

**The density is compact; the *leading* is not.** This is the central tension of the system and it resolves one way: **tight boxes, generous line-height.** 12px gaps between the header tiers, but 30px leading on the body copy. The page feels tight to the eye and reads with dignity — the two requirements are not in conflict once leading is decoupled from spacing.

**Grid:**
- Mobile (the reference): **single column**, content width `100%` with 16px gutters; the book page uses a **2-up micro-grid** (cover | facts) at ≥ 400px and stacks at 360px with the cover leading
- Catalog / shelf: **2-up card grid** at 360px (per the Phaidon/Taschen adaptation), 3-up at 640px+, 4-up at 1024px+
- Desktop: **12-column** grid, 1200px max content width, 24px gutters, sidebar-free — the site is a catalog, not a magazine
- **RTL-native:** all grid and flex work uses logical properties (`ms-`/`me-`, `ps-`/`pe-`, `start`/`end`); the grid's first column is the *right* column under RTL

**Layout principles:**

1. **The answer-first rule.** Above the fold on a book page there is nothing but the four tiers. No hero image, no search form, no promotional band, no "related books" teaser — the legacy's blurred full-bleed photo behind a 9-field search form is retired precisely because it pushed the answer below the fold.
2. **The thumb-zone bar.** The order action is a fixed bottom bar (thumb reach, 56px tall targets), present on every book page. It is the only fixed element on the page.
3. **Vertical rhythm over horizontal density.** Sections separate with 32–48px of space and a hairline, not with boxes and shadows. The page should read as a printed record.
4. **Cards are flat and bordered, never elevated.** A 1px `frame` border and a `paper` ground; no drop shadows, no rounded-2xl cards, no glassmorphism. Dignity is not chrome.
5. **The description is a document panel.** The WYSIWYG content renders in a bordered panel with a 60–70 character measure, generous leading, and styled lists — never a raw paste, never collapsed.
6. **Targets ≥ 44px** on every interactive element; the staff Order Card targets are **≥ 56px** (a tablet on a busy counter, fingers in motion).

### Accessibility Considerations

**This section is a set of hard rules, not aspirations. NFR-14 requires WCAG 2.1 AA plus a manual keyboard and Arabic screen-reader pass.**

- **Contrast, verified:** `#BE1348` on paper **6.22:1** (AA, and enough for normal text) · ink **17.40:1** (AAA) · ink-muted **8.86:1** (AAA) · ink-faint **5.33:1** (AA) · stock-available **6.57:1** · stock-on-order **5.02:1** · stock-out **7.80:1** · brand-700 **8.09:1** (AAA) · brand-900 **10.85:1** (AAA). **`frame` (#E8E9EB, 1.21:1) is decorative only** — never a meaning-bearing divider, never text.
- **Never color alone.** Every stock state and every edition badge pairs its color with an Arabic label and an icon. The four-tier hierarchy is carried by size and weight, not hue.
- **Focus is always visible:** 2px `ink` ring with a 2px offset on every interactive element, including inside the thumb bar, the jacket-pair viewer, the summary reader, and the cart tray. Never `outline: none` without a replacement.
- **RTL is an accessibility concern, not just a layout one.** Correct mirroring of focus order, of the back/forward affordances, of the cart drawer's edge, and of the thumb bar's anchor side. A mirrored-but-wrong screen reader order is a broken screen reader order.
- **Arabic screen-reader pass (NFR-14):** every interactive element carries an accessible name in Arabic; the stock chip announces its state ("نفدت — طبعة 2024 متوفرة"), the Edition Passport announces the edition lineage in one coherent string, and the thumb bar's actions announce "طلب" not "زر". `aria-live="polite"` on the cart count and on the order confirmation.
- **Motion:** all transitions ≤ 200ms and disabled under `prefers-reduced-motion`; no parallax, no auto-advancing shelf carousel, no entrance animation on the above-fold content (the legacy's fading hero is retired).
- **Touch targets:** ≥ 44px everywhere, ≥ 56px in the admin. The thumb bar's primary action is a full-width 56px target.
- **The jacket-pair viewer and summary reader are full-screen dialogs** and must trap focus, close on Escape, return focus to the element that opened them, and restore the exact scroll position — the WCAG 2.1 pattern for modal dialogs, applied to our two new surfaces.
- **Text resizing:** the layout holds at 200% zoom and 320px width without horizontal scrolling (WCAG 1.4.10 reflow) — a real risk on a fixed-height, no-scroll book page, and the reason the four-tier hierarchy uses flexible heights rather than hard pixels.

## Design Direction Decision

### Design Directions Explored

Six directions were explored as full 360×640 renderings of the book page — the FR-2 contract surface — in an interactive showcase (`ux-design-directions.html`, with standalone full-screen pages per direction in `ux-design-directions/`). Every direction was **measured programmatically**, not judged by eye: all six achieve zero overflow at 360×640 and all nine FR-2 elements above the fold. The differences are therefore not about contract compliance but about *where the answer lands* and *how strongly the trust layer speaks*.

| # | Direction | Thesis | Signature | Trade-off |
|---|---|---|---|---|
| 1 | **السجل الرسمي** (The Official Record) | The page as an official record; the Passport is a bordered block with the seal rule | Four tiers stacked; price at y=169 | Strongest FR-2 compliance and clearest brand identity |
| 2 | **المحطة الأولى** (The Front Counter) | Every fact in a labelled "slot"; a 2×2 grid | Price/stock/edition/pages in cells | Fastest to scan — but closest to a generic store |
| 3 | **المحرر** (The Editorial Desk) | Publisher-grid cover-as-hero; generous whitespace; print details as marginalia | Large cover, print details as marginalia | Most beautiful — heaviest, and riskiest for FR-2 |
| 4 | **الختم** (The Seal) | Seal-forward identity: maroon band, seal-framed cover, full-brand-color Passport | Price at y=358 | Strongest differentiation — risks feeling heavier than "warm" |
| 5 | **المحادثة** (The Conversation) | The page as a human exchange; prose carries the facts | "سنرسل طلبك ونتصل بك" stated plainly | Warmest and most humane — but the slowest to read; price risks becoming prose rather than fact |
| 6 | **بطاقة المفهرس** (The Library Card) | Catalogue-card density; every fact a labelled row | Price at y=293, below six rows | Maximum information density — reads like a database |

Two corrections were applied to the mockups during verification, both in service of FR-2's *intent* rather than its letter: Direction 5's price was pulled out of prose (so "how much" is a fact, not a phrase), and Direction 6 gained an explicit attribution row (so "who publishes this" remains a labelled fact). Several corrupted mixed-script strings in mockup copy were also corrected.

### Chosen Direction

**Direction 1 — السجل الرسمي (The Official Record), adopted as the design foundation.**

The page is composed as an official record, not as a storefront. The cover leads; the currency line sits directly beneath it; the facts (stock, price, attribution) follow; the action lives in a fixed thumb bar. The **Edition Passport** is a bordered block with a maroon rule on its inline-start edge — the seal's frame language applied to an edition record — carrying the edition number, print date, an "الطبعة الحالية" badge, and a working successor link.

What Direction 1 commits to, concretely:

- **A four-tier vertical hierarchy** on the book page: Identity → Currency → Facts → Action. The price lands at y=169, so the shop answer arrives in the first glance rather than after a scan.
- **The Passport as a distinct object**, visually separated from the header tiers by its border and rule, so the legal answer is present without becoming an obstacle.
- **Borders and rules instead of shadows and elevation** — flat, printed, official. No rounded-xl cards, no glassmorphism, no elevation.
- **The thumb bar as the only fixed element** on the page, carrying the order action, look-inside, and the shop phone as fallback.
- **A warm paper ground** (`paper-tint`) for the description panel, so the page reads as paper rather than as a screen.

**Adopted decisions made alongside the direction (these are now binding on steps 10–13):**

| Decision | Choice | Consequence for later steps |
|---|---|---|
| Cart surface | **Bottom sheet drawer** (~85% height, header + items + running total + «إتمام الطلب»), closes on swipe-down or Escape | Step 10 specs the journey; step 11 specs the component; one-thumb operation consistent with the thumb bar |
| Checkout path | **One-screen form** (name, phone, city, note) with cart summary and computed total above; submits to the Order Ledger; the confirmation states that a human will call | WhatsApp remains a *prefilled* path (tap-to-chat from the order card, and a prefilled message carrying the cart and total) but is **not** the primary submit |
| Staff order entry | **Inline quick-add row inside the Order Ledger** (title, qty, price, phone, city, note, large «أضف» button) — staff never leave the Ledger to log a phone order | Step 10 specs the ≤30-second flow; step 11 specs the row as a Ledger component, not a separate screen |
| Desktop book page | **Two-column layout** with the sticky action rail: cover + facts on the start (right) side, description and related content on the other, thumb bar becomes a sticky right rail | Step 13 formalises the breakpoints; the same DOM serves both, so FR-2's mobile contract is untouched |
| Admin language | **Arabic RTL throughout** — the Order Card's states (تم التواصل / تم التجهيز / تم) and every admin label are Arabic RTL | The Zero-Nephew principle, not the Django admin's LTR habit, is the model; the shop team's Darija/French reality is served by the copy, not by the layout direction |
| Print | **Print stylesheet for both the packing slip and the Edition Passport** — a staff member can print an edition record for a lawyer or a customer | Step 13 defines the print surface; it reuses the Passport's visual language in monochrome |

### Design Rationale

**Why Direction 1 wins on the product's own terms.** The defining experience is the five-second answer (step 7). Direction 1 places the price at y=169 and the stock chip alongside it — the two facts a shopper most needs — in the first glance, while the edition currency sits immediately below in the same visual lead. It satisfies both halves of the defining experience: the shop answer and the legal answer land together, neither blocking the other.

**Why it wins against Direction 4 (the closest rival).** Direction 4 is the more distinctive design, and that is exactly why it loses. Its maroon band and full-brand-color Passport push the price down to y=358 — the visitor scans past a branded object before learning the price. For a site whose entire promise is *"know what it costs before you decide,"* spending the first screen on brand expression inverts the priority. Direction 1 keeps the brand in the **structure and the rules** — the seal rule on the Passport, the seal badge, the border language — rather than in a band that costs vertical space. The identity is still unmistakably Dar Al Afak; it just doesn't get in the way of the answer.

**Why it wins against Direction 2 (the other close rival).** Direction 2's 2×2 grid is faster to scan and equally compliant, but the grid is a generic commerce pattern. A visitor should be able to tell Dar Al Afak from a competitor at a glance — Direction 2's flat labelled cells read as any store. Direction 1's document-like composition (a record with tiers, a ruled Passport, a printed description panel) is the pattern *no* e-commerce competitor uses, because no e-commerce competitor has editions.

**Why it wins against Directions 5 and 6.** Direction 5's warmth is desirable but it dissolves the price into prose, which weakens the contract's intent. Direction 6's density is efficient but reads as a database — the opposite of "a scholarly publisher's record." Direction 1 holds the middle: a printed record that still answers like a shop.

**Why this satisfies the emotional goals.** "Quiet confidence — the certainty of knowing" (step 4) is an official-record feeling. A stamped, ruled, dated document *is* the visual language of certainty — the same reason a legal code has a colophon. The design does not persuade; it states.

**Why it satisfies the constraint set.** The flat bordered surfaces keep the payload tiny (no shadows, no imagery beyond the cover, one seal mark); the vertical hierarchy is what makes the nine-field contract satisfiable at 360×640 at all; the RTL structure is native rather than mirrored; and the legacy's continuity assets (breadcrumb, header phone, «إصدارات جديدة» shelf) slot into the record structure without redesign.

### Implementation Approach

**The Direction 1 pattern, applied as a system.** Every page is composed as a *record*: a breadcrumb line, a hierarchy of tiers, a ruled or bordered block for anything that is a statement of fact (the Passport, the description panel, the stock chip), and a fixed action bar on book pages.

**On the book page (mobile, 360×640):**

| Tier | Content | Treatment |
|---|---|---|
| 1 — Identity | Jacket-pair cover (front + back composed), Arabic title, author(s) | Cover leads; title at `display`; author in Latin, kept whole when French; the whole image is one tap from the jacket-pair viewer |
| 2 — Currency | Edition number, print date, current/non-current mark | One line with the seal badge; the Passport block sits directly beneath, bordered with the maroon inline-start rule |
| 3 — Facts | Stock chip, fixed retail price, publisher attribution | Stock chip and price side by side; attribution line beneath, distinguishing "صدر عن دار الأفق" from "نُشر لـ [X]" |
| 4 — Action | Order, look-inside, shop phone | Fixed bottom thumb bar, 56px targets — the only fixed element on the page |

**Below the fold:** the description panel (sanitized WYSIWYG, styled in a warm paper ground), a second quieter link to look-inside at the end of the description, and related works / other editions.

**The record block, defined once.** The Passage is the single reusable pattern for a bordered statement of fact: a 1px `frame` border, a `paper` or `paper-tint` ground, and — where the block asserts authority (the Passport) — a 3px `brand-500` rule on the inline-start edge. The Passport, the description panel, and the stock chip's expanded state all use it, with the maroon rule reserved for the block that speaks in the publisher's name.

**On the home page:** the «إصدارات جديدة» shelf (FR-32) is a dated, browsable record — entries newest first, bounded to 30 days, each showing the book's current honest stock state — rendered with the same `BookCard` used in the catalog. The legacy shelf's shape is retained; its rigour is new.

**On desktop (≥1024px):** the book page becomes two columns. The start (right) column holds the cover and the fact tiers; the other holds the description and related content; the thumb bar becomes a sticky action rail. The DOM is unchanged — only the layout reflows — so the FR-2 mobile contract is never at risk.

**In the admin:** the same record logic, in Arabic RTL. The Order Card is a bordered record whose states (تم التواصل / تم التجهيز / تم) are stated, timestamped, and never dependent on memory; the Ledger's inline quick-add row is the single place a phone order is entered.

**Rules that make the direction stick:**
- One visual emphasis per screen — the thing being judged gets the maroon; nothing else competes.
- Facts are stated in a ruled block, never in a floating card.
- Any screen that can be answered in one viewport must be; the answer never waits on a scroll.
- Every surface a visitor can act on is reachable by thumb on mobile and by pointer on desktop.

**Where this deliberately departs from the alternatives:** no horizontal scrollers, no carousels, no elevated cards, no gradient bands, no hero imagery above the fold, and no colour used as meaning. The page is a record, and a record does not decorate itself.

## User Journey Flows

### Journey 1 — The Five-Second Answer (J-1 · Youssef, the law student)

**Goal:** arrive from Google or a class-group share and know what the book is, which edition, whether it exists, what it costs, and how to get it — without scrolling, without a call, on 3G.

```mermaid
flowchart TD
    A([Arrive: Google / WhatsApp share / QR poster]) --> B[Book page — prerendered, 360×640]
    B --> C{Five-second answer<br/>9 elements above fold?}
    C -->|Yes| D[Title · Cover · Author<br/>Edition · Print date<br/>Stock · Price · Attribution · Order]
    C -->|No| C1[FAIL — rebalance tiers; never add scroll]

    D --> E{Tap intent}
    E -->|Cover| F[Jacket-pair viewer]
    E -->|"انظر داخله"| G[In-page summary reader<br/>watermarked PDF, page 1]
    E -->|"اطلبه الآن"| H[Add to cart tray<br/>keep browsing]
    E -->|Successor link| I[Current edition<br/>single hop]

    F --> F1[Front / back / extra shots<br/>pinch-zoom, swipe, counter]
    F1 --> F2[Close — restores scroll + focus]

    G --> G1[Read, swipe pages]
    G1 --> G2[Close — back to exact position]

    H --> H1[Cart persists across reload]
    H1 --> H2{Browse more?}
    H2 -->|Yes| B
    H2 -->|No| J[Checkout — one screen<br/>name · phone · city · note]

    D --> K[Share link back to group]
    K --> K1[OG unfurl:<br/>cover + Arabic title + author]

    style D fill:#BE1348,color:#fff
    style C1 fill:#A31621,color:#fff
    style K1 fill:#0F6B3F,color:#fff
```

**Entry points:** Google (dominant), a class-group WhatsApp share, a QR poster, the FR-32 shelf, a related-editions link, a legacy URL (single-hop 301).

**Success looks like:** the visitor knows the price and the edition in one glance, and never asks "which edition is this?" — the answer was on the page.

**Where it can go wrong:**
- **The cover is the hero but competes with the answer** → the tier system forbids decoration above the fold; if the cover pushes the price below y=320, the cover shrinks, not the facts.
- **The legacy 9-field search form** → retired. Arrivals land directly on a book page or the shelf; a search field exists in the header but is not a hero.
- **A failed image load leaves a hole** → the cover has a fixed aspect ratio and a `paper-tint` ground, so a missing cover never shifts the tiers.
- **Look-inside becomes a download** → the summary opens in the reader; there is no `download` affordance anywhere in the flow.

**Recovery:** every overlay returns focus and scroll position; Escape closes; the thumb bar is always reachable.

---

### Journey 2 — The Edition Truth (J-2 · Maître Benkirane, the attorney)

**Goal:** learn which edition is current, and land on it without a phone call.

```mermaid
flowchart TD
    A([Deep link to a book page]) --> B[Read Edition Passport<br/>edition no. · print date · seal badge]
    B --> C{Is this edition<br/>the current one?}

    C -->|Yes — current| D[Seal badge «الطبعة الحالية»<br/>no successor shown]
    D --> E[Order or share]

    C -->|No — superseded| F[Non-current badge +<br/>dated archive line<br/>"the code as it stood in 2019"]
    F --> G[Successor link<br/>"الطبعة 2024 تحلّ محلّ هذه →"]
    G --> H[Current edition page<br/>single hop]
    H --> B

    C -->|No successor exists| I[Out of print:<br/>«نفدت» chip + next step]

    F --> J[Browse Edition Archive<br/>other editions of the same work]
    J --> B

    style G fill:#BE1348,color:#fff
    style F fill:#F8C9D8
    style I fill:#A31621,color:#fff
```

**The rule that governs this whole flow:** *no superseded edition is ever presented as current, and no dead end appears without a way forward one tap away.*

**Success looks like:** the attorney's question ("which edition do I need?") is answered on the page; the successor link means he never calls to ask.

**Where it can go wrong:**
- **Two editions of the same code look identical** → the legacy shows only a bare year. We show edition number *and* print date in the same line as the title, always.
- **The archive line is confusing** → it is dated and phrased historically ("the code as it stood in 2019"), not as a current offer. Superseded editions are never purchasable.
- **The successor link 404s** → the relation graph is acyclic-enforced at save; a missing successor renders as an archive line without a link, never a broken anchor.

**Recovery:** the archive browsing path always returns to the current edition via the Passport.

---

### Journey 3 — The Restock Plan (J-3 · Haj Larbi, the bookshop owner)

**Goal:** plan a restock on honest stock states, without an account.

```mermaid
flowchart TD
    A([Home page or category page]) --> B[«إصدارات جديدة» shelf — FR-32<br/>dated, newest first, 30-day window]
    B --> C[Each entry shows the book's<br/>current honest stock state]

    C --> D{Stock state?}
    D -->|متوفر| E[Add to cart<br/>or note for restock]
    D -->|متوفر طلبًا| F[«Notify me»<br/>ordered, not yet here]
    D -->|نفدت| G[Out-of-print chip<br/>+ one-tap successor link]
    D -->|No successor| G2[Archive framing:<br/>the edition as it stood]

    E --> H[Carts multiple titles<br/>the code + its commentary<br/>a restock list]
    H --> I[Checkout — one screen]
    F --> F1[Wait — order not here yet]
    G --> H2[Order the successor instead]
    H2 --> I
    I --> J[Order lands in the Ledger<br/>parrot sounds]

    A --> K{Return visit?}
    K -->|R3| L[Restock Radar<br/>"new since your last visit"]
    L --> B

    style B fill:#BE1348,color:#fff
    style J fill:#0F6B3F,color:#fff
```

**Success looks like:** Haj Larbi builds a restock list on stock states he can trust, and the order lands in the ledger without a phone call or an account.

**Where it can go wrong:**
- **The shelf shows a restock as "new" indefinitely** → FR-32 is bounded to the last 30 days; the Restock Radar (R3) reads the *full* change log since the last visit, not the shelf's window. These are deliberately different surfaces.
- **A price is missing on a shelf card** → the price is a fixed retail value on the book, so it renders in the server HTML; the card never shows a "price on request" placeholder.
- **"متوفر" is wrong on arrival** → stock states are what staff set; an uncontacted order older than 4 working hours is flagged in the admin, and an out-of-print book always offers its successor.

**Recovery:** an empty shelf (no changes in 30 days) shows a dated statement and a browse CTA — never a blank area.

---

### Journey 4 — The Order Closes in Three Taps (J-5 · the shop team)

**Goal:** an order that arrives is seen, heard, and acted on the same working day, with zero dependence on memory.

```mermaid
flowchart TD
    A([Order arrives:<br/>web · WhatsApp · phone]) --> B[Parrot sounds on tablet<br/>+ ntfy push + email — within 60s]
    B --> C[Order Card opens in the Ledger<br/>stale orders flagged first<br/>uncontacted > 4 working hours]

    C --> D{Entry route}
    D -->|Phone order| E[Inline quick-add row<br/>title · qty · price · phone · city · note]
    D -->|Web / WhatsApp| F[Order already in the Ledger<br/>with customer details]

    E --> G[«أضف» → order created<br/>parrot fires]
    F --> G

    G --> H[Tap the customer's number<br/>call or WhatsApp]
    H --> I[«تم التواصل»<br/>timestamped]
    I --> J[Prepare the books]
    J --> K[«تم التجهيز»<br/>timestamped]
    K --> L[Hand over / deliver]
    L --> M[«تم»<br/>timestamped]
    M --> N[Print packing slip]

    C --> O{Order abandoned?}
    O -->|Yes| P[«ملغى» with reason]

    style B fill:#BE1348,color:#fff
    style M fill:#0F6B3F,color:#fff
    style P fill:#A31621,color:#fff
```

**The rule:** *nothing depends on memory.* Every state is a tap, every tap is timestamped, and an order nobody has touched flags itself.

**Success looks like:** the owner can look at the tablet and know, without asking anyone, which orders are unanswered.

**Where it can go wrong:**
- **The parrot is missed** (the tablet is behind the counter, someone is on the phone) → the Ledger is the source of truth, not the sound. The flag, not the noise, is what guarantees the order is seen.
- **Staff enter the same phone order twice** → the inline row searches existing titles; a duplicate order for the same phone within a short window prompts "هل هذا الطلب موجود؟" before creating a second one.
- **Staff don't know what "prepared" means** → the state buttons use the shop's own words and their tap order is the operational order. No developer vocabulary anywhere (the Zero-Nephew bar).
- **An order arrives with no title match** → the row accepts free text; the book can be attached later without losing the order.

**Recovery:** cancelling is one tap and requires a reason (which frees the stock state and appears in the change log).

---

### Journey 5 — A New Edition Live in Five Minutes (J-4 · Chafika or Mohcine)

**Goal:** a new edition from the printer is live on the site before the boxes are unpacked.

```mermaid
flowchart TD
    A([New edition arrives from the printer]) --> B[Admin → Books<br/>open the previous edition]
    B --> C[«نسخة جديدة» — clone<br/>title, author, category, price,<br/>dimensions, summary all carry over]
    C --> D[Edit: edition number<br/>print date · ISBN · price]

    D --> E{Jacket pair}
    E -->|Office phone camera| F[Shoot front + back<br/>one screen capture each]
    E -->|Already have scans| G[Drop into Scanner Bridge]
    F --> G
    G --> H[Server-side processing:<br/>resize · strip metadata · watermark]
    H --> I[Preview both covers + summary<br/>watermark visible]

    I --> J[Summary scan<br/>watermarked, median ≤ 5 MB]
    J --> K[Review]
    K --> L[«نشر» — publish]

    L --> M[Live on the site<br/>+ 301 from the previous URL if needed]
    M --> N{Under 5 minutes?}
    N -->|Yes| O([Success])
    N -->|No| P[Find the slow step<br/>and fix the pattern]

    style H fill:#BE1348,color:#fff
    style O fill:#0F6B3F,color:#fff
    style P fill:#B45309,color:#fff
```

**The rule:** *the admin is judged by the Zero-Nephew metric — if the boss's nephew has to be called, the design failed.*

**Success looks like:** one staff member, no developer, signed in as themselves, new edition live in under 5 minutes.

**Where it can go wrong:**
- **Cloning carries over the wrong stock state** → the clone resets stock to a neutral "غير محدّث" state, so a new edition never inherits an old edition's availability by accident.
- **The clone carries over the old edition's successor link** → the relation graph is recomputed on publish; the new edition inherits the predecessor and the old one is marked superseded, never the reverse.
- **A scan is uploaded unwatermarked** → watermarking happens server-side at ingest, before the file is ever stored (NFR-8: 100% of published scans). Staff cannot bypass it, and the preview shows the watermark so a mistake is visible before publishing.
- **An upload is too large or the wrong type** → rejected server-side with a plain-language message (NFR-10), never a stack trace.

**Recovery:** publishing is reversible — an unpublish returns the book to draft, and the previous edition stays live in the meantime. A failed publish leaves the draft intact.

---

### Journey Patterns

**Navigation patterns**
- **Deep-link first:** every journey can start from a single book URL; no journey requires landing on a home page first
- **Breadcrumb continuity:** the legacy pink breadcrumb is retained on every content page, carrying the same path the legacy had — SEO and muscle memory both survive
- **The thumb bar as the constant:** on any page with an action, the action bar is fixed at the bottom; the scroll position never changes where the action lives
- **One tap back from the answer:** successor links, related editions, and shelf entries all resolve in a single hop — never "go back to search and find it again"

**Decision patterns**
- **The three-state stock rule:** every stock state carries its own next step; a dead end never appears alone
- **The current-edition rule:** a page either shows the current edition or offers a one-tap path to it; never both, never neither
- **The request-not-purchase rule:** every order surface says *request* and states that a human confirms — no surface implies instant fulfilment (DR-4)
- **The no-account rule:** no journey passes through a registration, login, or account wall — the phone number is the only identity

**Feedback patterns**
- **The stamp:** a state change leaves a visible timestamped mark, never a transient toast alone
- **The parrot:** every order creates three notifications (sound, self-hosted ntfy push, email) — but the Ledger is the source of truth, because the sound can be missed
- **The flag:** a state that needs attention (stale order) raises itself to the top of the Ledger rather than waiting to be found
- **The restore:** every overlay returns focus and scroll position to exactly where it was opened from
- **The honest empty state:** an empty result echoes the query and offers categories plus a browse CTA — never a scolding blank page

---

### Flow Optimization Principles

1. **Steps to value are counted in taps, not screens.** The five-second answer costs *zero* taps. Look-inside costs one tap from the page (two from a card). The successor link costs one. An order request costs one from a book page and three from the cart.
2. **The network is never in the critical path of comprehension.** Every public journey's first screen is prerendered with all nine FR-2 fields in the HTML (NFR-16). Nothing loads before the answer.
3. **Every decision point carries its own next step.** A stock state, an edition state, and an empty result each name what to do next. The visitor never faces a dead end.
4. **Nothing depends on memory — for visitors or for staff.** Order states are stamped and flagged. Edition currency is stated. Stock is stated. If it isn't on the page, it isn't known.
5. **Errors are states, not stops.** An out-of-print book is a page. An empty shelf is a page. A failed upload is a message with a fix. The only true stop is the absence of a book, which never happens on a linked URL.
6. **The staff flow is designed to the clock.** A phone order in ≤30 seconds; a new edition live in <5 minutes; any order uncontacted for 4 working hours flags itself. These are budgets, and each flow is measured against them.
7. **One step of friction per journey, maximum.** The site never asks for anything it doesn't need: no account, no address (a city plus a phone number suffices), no confirmation step before an order request, no CAPTCHA on the public path.
8. **Every journey ends in a shareable artifact.** A book link unfurls with cover and title; an order confirmation states plainly what happens next; a staff member can print a packing slip. The journey's output is something the customer can pass on.

## Component Strategy

### Design System Components

**The split rule, applied consistently:** *if the semantics are ours, build it; if the semantics are universal, borrow it.* Dar Al Afak meaning — the seal, edition truth, stock honesty, the record block — cannot come from a library, because no competitor has it and no library will. Universal interaction semantics — overlay behaviour, focus trapping, form control mechanics, menu keyboard handling — are solved problems, and we borrow them rather than re-solving them.

**Borrowed primitives (unstyled — behaviour only, our skin):**

| Primitive | Source | Why it's a borrow |
|---|---|---|
| `Dialog` | Radix | Focus trap, Escape, scroll lock, focus restore, `aria-modal` — a solved problem; we supply the record block and the CTA hierarchy inside |
| `Popover` / `Tooltip` | Radix | Positioning, collision detection, dismissal |
| `DropdownMenu` | Radix | Menu keyboard semantics (arrow keys, typeahead, Escape) |
| `Tabs` | Radix | Roving tabindex, `aria-selected`, panel wiring |
| `Toast` | Radix | Live-region announcement — needed for the cart count and the order confirmation |
| `Select` / `Combobox` / `Checkbox` / `Radio` / `Switch` / `TextField` | React Aria | Form-control semantics and keyboard behaviour that are genuinely hard to get right; React Aria's RTL handling is a direct reason for choosing it |
| `Slider` | React Aria | Quantity control in the cart |
| `VisuallyHidden` | Radix | Screen-reader-only text |

**Explicitly not adopted:** any styled component library's appearance — no MUI, no Chakra, no Ant tokens. We use their behaviour, never their look.

**Custom components (Dar Al Afak semantics):** Edition Passport · StockChip · OrderCard · BookCard · AttributionLine · WhatsNewShelf · Seal · RecordBlock · ThumbBar · CartSheet · JacketPairViewer · SummaryReader · PriceTag · Breadcrumb · StateStamp · OrderQuickAddRow · SearchResultGroup · DescriptionPanel · PublishWithUs.

---

### Custom Components

#### EditionPassport

**Purpose:** make edition currency — the product's moat — a first-class, legible object on every book page.

**Usage:** the book page, directly beneath the currency tier. Renders in three states.

**Anatomy:**
- **Rule:** a 3px `brand-500` bar on the inline-start edge — the seal's frame language applied to an edition record
- **Title:** «جواز الطبعة» in Naskh, `brand-900`
- **Badge:** «الطبعة الحالية» (current) · «غير محدّثة» (superseded) — always present, never colour-only
- **Record line:** edition number · print date · page count · ISBN
- **Successor link:** «الطبعة 2024 تحلّ محلّ هذه ←» — present only when a successor exists
- **Archive line:** dated, historical framing («القانون كما كان عليه في 2019») — only on superseded pages

**States:** `current` (seal badge, no successor) · `superseded` (non-current badge, successor link, archive line) · `out-of-print` (no successor; the stock chip carries the state) · `unlinked` (successor relation missing — renders the archive line without a link, never a broken anchor)

**Accessibility:** the whole block is a `<section aria-labelledby>`; the successor link announces its full meaning («الطبعة 2024 تحلّ محلّ هذه — انتقل إلى الطبعة الحالية»); the badge text is the state, not the colour. In print it renders as a bordered monochrome record.

---

#### StockChip

**Purpose:** state availability honestly, and always attach a way forward.

**Usage:** book page (facts tier), `BookCard`, shelf entries, search results, cart line items.

**Anatomy:** icon + Arabic label. Never a bare colour, never a spinner.

**Variants:**
- `available` — «متوفر», green, filled
- `on-order` — «متوفر طلبًا», amber, filled
- `out-of-print` — «نفدت», red, outlined
- `notify` — «أخبرني عند التوفّر», the action paired with `on-order`

**The rule:** *a dead end never appears alone.* `out-of-print` always renders alongside the successor link; `on-order` always renders with the notify action.

**Accessibility:** the chip's accessible name is the full state in Arabic («نفدت — طبعة 2024 متوفرة»); the icon is `aria-hidden`.

---

#### RecordBlock

**Purpose:** the single reusable pattern for a bordered statement of fact — the structural signature of Direction 1.

**Usage:** the Edition Passport (with the maroon rule), the description panel, the expanded stock chip, the shelf section, the order card body.

**Anatomy:** 1px `frame` border, `paper` or `paper-tint` ground, optional 3px `brand-500` inline-start rule, 16px padding, optional title row.

**Variants:** `plain` (border only) · `authoritative` (maroon rule — used only where the publisher speaks in its own name) · `tinted` (`paper-tint` ground) · `flush` (no padding, for tables)

**Accessibility:** semantic element choice (`<section>`, `<fieldset>`, `<article>`) rather than a styled `<div>`; headings are real headings, so the document outline is navigable.

---

#### ThumbBar

**Purpose:** put the order path in the thumb zone, and keep it there.

**Usage:** every book page (mobile: fixed bottom bar; desktop: sticky action rail on the start side).

**Anatomy:** primary CTA «اطلبه الآن» (full-width, 56px) · secondary «انظر داخله» (outline) · shop phone as tertiary (text link, `tel:`)

**States:** `default` · `hover` (`brand-700`) · `active` (`brand-900`) · `disabled` (only when the book is out of print *and* has no successor — then the bar is replaced by the successor link, never disabled-empty) · `compact` (tablet, 48px)

**Accessibility:** a `<nav aria-label="إجراءات الطلب">` landmark; the primary action announces «اطلب هذا الكتاب»; on mobile it is pinned with `env(safe-area-inset-bottom)`; on desktop it becomes a sticky rail without changing the DOM order, so the reading order stays identical.

---

#### CartSheet

**Purpose:** hold a multi-item order without ceremony — a tray, not a room.

**Usage:** opens from the cart badge in the header; reachable from any book page.

**Anatomy:** header (item count + close) · line items (cover thumb, title, quantity stepper, line total, remove) · running total · «إتمام الطلب» CTA · secondary «متابعة التصفّح»

**States:** `empty` (honest, with a browse CTA) · `open` · `updating` (quantity change recomputes the total inline — no full reload) · `persisted` (the count badge survives a page reload)

**Interaction:** swipe-down or Escape to close; focus returns to the trigger; the sheet is a Radix Dialog underneath, but its structure, its item anatomy, and its CTA hierarchy are ours.

**Accessibility:** `aria-modal`, focus trapped, the running total announced via `aria-live="polite"`, each line item's quantity stepper labelled in Arabic, remove button labelled «احذف [عنوان الكتاب]».

---

#### JacketPairViewer

**Purpose:** let a visitor *recognise* the physical book — front, back, and any other shots — before deciding.

**Usage:** one tap from the jacket-pair image on the book page.

**Anatomy:** full-screen overlay · image (front / back / extra shots) · counter («٢ / ٣») · zoom control · close control

**Interaction:** swipe between images, pinch to zoom, double-tap to zoom; zoom never traps page scroll; Escape or the close control dismisses; **the exact scroll position and focus are restored on close.**

**States:** `single` (one image only — no counter, no swipe) · `multi` · `zoomed` · `loading` (a `paper-tint` ground with a fixed aspect ratio, so the layout never jumps)

**Accessibility:** `role="dialog"`, `aria-label="غلاف الكتاب"`, each image labelled («الغلاف الأمامي» / «الغلاف الخلفي»), counter announced as «الصورة ٢ من ٣», arrow keys move between images.

---

#### SummaryReader

**Purpose:** let a visitor judge the book without a bus ride — and make the moat a feature rather than a download.

**Usage:** the «انظر داخله» action in the thumb bar; a quieter link at the end of the description.

**Anatomy:** full-screen overlay · pdf.js-rendered pages · page navigation (swipe / arrows / page number) · close control · a «الصفحة N من M» indicator

**States:** `loading` (skeleton page shape, no layout shift) · `reading` · `error` (plain-language message plus a phone fallback) · `absent` (the book has no summary — the action is simply not rendered; no dead button)

**Implementation:** pdf.js inside an iframe, serving the **already-watermarked** PDF (NFR-8 — the browser never receives an unwatermarked file). R1 opens at page 1; page-anchored deep links arrive with search-inside (J-8, R3).

**Accessibility:** the iframe is titled; pages are navigable by keyboard; `aria-live` announces the page number on change.

---

#### DescriptionPanel

**Purpose:** present the publisher's own copy — properly typeset, never raw.

**Usage:** below the header tiers on the book page.

**Anatomy:** a `RecordBlock` (tinted variant) with the heading «نبذة عن الكتاب» and the sanitized WYSIWYG content.

**Implementation:** the Django-admin WYSIWYG field is **sanitized server-side on render** against an allow-list (`p`, `ul`, `ol`, `li`, `strong`, `em`, `br`, `a[href]`) with `script`, `style`, event handlers, `iframe`, `object`, and inline `style` stripped. Output is scoped to a `.book-description` container so no rule escapes into the page. The container defines its own type scale, line-height (1.9), 60–70 character measure, and list markers on the correct side.

**States:** `present` · `absent` (the panel is not rendered — never an empty bordered box) · `plain` (a book with no rich text falls back to a single styled paragraph)

**Accessibility:** the sanitiser is a security surface, not a cosmetic one (NFR-10, NFR-14). The heading is a real `<h2>`; lists are real lists.

---

#### AttributionLine

**Purpose:** make "who actually publishes this" a legal fact, not a text field.

**Usage:** the book page facts tier; `BookCard` detail line; the admin book form.

**Anatomy:** the role label in `ink-faint` («صدر عن» / «نُشر لـ») + the publisher name in `ink`.

**Variants:** `published-by` (دار الأفق) · `distributed-for` (a third party) · `co-published`

**Accessibility:** the role and the name are in one accessible string, so a screen reader says «صدر عن دار الأفق للنشر» rather than two disconnected fragments.

---

#### OrderCard

**Purpose:** let staff close an order in three taps of truth, with nothing depending on memory.

**Usage:** the Order Ledger.

**Anatomy:** customer name · phone (tap-to-call, `tel:`) · city · items list · total · note · state row · timestamps · a «طباعة وصل الإرسال» action

**States:** `new` (جديد) · `contacted` (تم التواصل) · `prepared` (تم التجهيز) · `done` (تم) · `cancelled` (ملغى, with a required reason) · `stale` (a flag on any state, not a state of its own — uncontacted >4 working hours)

**Interaction:** tapping the state advances it; each advance is a single tap with a timestamp, and the button labels are the shop's own words in operational order. **No confirmation dialog** — a mis-tap is corrected by tapping the next state.

**Accessibility:** the state row is a radiogroup of buttons with `aria-pressed`; the stale flag is announced, not just coloured; the phone number is a real link so it dials on any device.

---

#### OrderQuickAddRow

**Purpose:** log a phone order in ≤30 seconds without leaving the Ledger.

**Usage:** the top of the Order Ledger.

**Anatomy:** title field (with a search-as-you-type dropdown over existing books) · quantity · price · phone · city · note · «أضف» button

**Interaction:** the title field matches existing books as you type; free text is accepted and the book can be attached later. A duplicate order for the same phone within a short window prompts «هل هذا الطلب موجود؟» before creating a second one.

**Accessibility:** every field has a visible Arabic label (never a placeholder-only field); the quick-add row is the first focusable element on the Ledger.

---

#### BookCard

**Purpose:** lead with the cover — and never truncate.

**Usage:** catalog grid, category pages, the FR-32 shelf, search results, related works.

**Anatomy:** cover (front only — one image, cheap bytes) · title · author · stock chip · price · edition badge (only when the edition is not the obvious one)

**States:** `default` · `out-of-print` (dimmed cover, «نفدت» chip, successor link) · `superseded` (non-current badge) · `new` (a «جديد» flag on the shelf)

**Content rules:** French titles render in `dir="ltr"` with `lang="fr"`, in Source Serif, **never truncated mid-word** — the legacy card bug, retired. The title clamps to two lines with an ellipsis *only* when the full title is still reachable on the book page.

---

#### The Seal

**Purpose:** turn the brand mark into a functional signal — a visual vocabulary for edition currency.

**Usage:** the Edition Passport's current-edition badge · the favicon · OG share cards · the admin header

**Anatomy:** the oval seal from `logo_daralafak.png`, rendered as a small maroon oval with white Arabic calligraphy.

**Implementation:** one SVG asset, served from the site's own origin, reused at three sizes (24px badge, 40px favicon, 1200×630 OG card). Never a raster re-upload per size.

---

#### Supporting components

**PriceTag** — the legacy's familiar price-badge format (70,00 د.م.) with the legacy's maroon; fixed retail value, never "price on request". **Breadcrumb** — the legacy pink breadcrumb, retained, RTL-mirrored. **StateStamp** — a timestamped state mark used on the Order Card and the admin. **WhatsNewShelf** — the FR-32 surface: dated entries, newest first, 30-day window, each showing the current honest stock state. **SearchResultGroup** — results grouped by legal structure (the code, its commentaries, related doctrine), each group labelled. **PublishWithUs** — the author-facing path.

---

### Component Implementation Strategy

**How the layers meet.** Every custom component is built from the same three inputs, and nothing else:

1. **Tokens** — colour, type, spacing, radius. A component never hard-codes a value; it reads a token. This is what makes "the token file is the single source of truth" (step 6) true rather than aspirational.
2. **A primitive** — where a library primitive provides correct behaviour, it is used *unstyled* and wrapped by our component. Where no primitive is needed (a static block), the component is plain markup.
3. **Our anatomy** — the component's structure, content rules, states, and Arabic strings. This is always custom.

**The pattern:**
```
<Radix.Dialog>            ← behaviour (focus trap, Escape, scroll lock)
  <RecordBlock>           ← our structure
    <ThumbBar>            ← our anatomy
      <button class="cta"> ← tokens only
```

**Rules that keep the library honest:**
- **No library CSS.** No `import 'radix/styles'` equivalent, no themed provider that injects look-and-feel. Radix and React Aria are used headless, always.
- **A primitive never leaks into a component's markup contract.** Our components accept plain props; if a consumer needs a primitive's ref, that is a sign the boundary is wrong.
- **Every custom component ships with an Arabic string table** (NFR-18) — never an inline literal, never a concatenation of fragments that would break RTL word order.
- **Every custom component is measured against the ≤1 MB first-view budget** before it ships, and audited against NFR-14 in the same release as the feature.
- **No physical-direction utilities** (`ml-`, `pr-`, `left-`) anywhere — logical properties only. A physical-direction utility is a review-blocking bug, not a style preference.
- **New components arrive additively.** Never as a patch to a third-party library's internals.

**Performance discipline:** the components above add no runtime JavaScript beyond what their primitives require. The book page's above-fold payload is HTML + CSS + the cover image; the cart sheet, viewer, and reader hydrate lazily and never block first paint.

---

### Implementation Roadmap

**Phase 1 — the contract (blocks everything else)**
| Component | Why first |
|---|---|
| `RecordBlock` | The structural signature of Direction 1; everything else is a variant of it |
| `StockChip` | Carries the honesty promise; appears in every surface |
| `AttributionLine` | The legal fact; small, and needed by FR-2 |
| `PriceTag` | FR-2 field; trivial and blocking |
| `Seal` | The brand signal; used by the Passport and OG cards |
| `EditionPassport` | The moat; needs RecordBlock + StockChip + Seal |
| `BookCard` | Needed by catalog, category, shelf, search, and related works |
| `ThumbBar` | The order path; FR-2 element and the conversion point |

**Phase 2 — the visitor's depth (J-1, J-2)**
`JacketPairViewer` · `SummaryReader` · `DescriptionPanel` · `Breadcrumb` · `StateStamp` · `WhatsNewShelf` · `SearchResultGroup`

**Phase 3 — the order (J-3, J-5)**
`CartSheet` · `OrderCard` · `OrderQuickAddRow` · the one-screen checkout form (React Aria fields + our RecordBlock)

**Phase 4 — the shop (J-4)**
The clone-to-edition flow · the Scanner Bridge drop-zone · the jacket-pair capture · the media preview with the visible watermark

**Phase 5 — the long tail**
`PublishWithUs` · the Gulf welcome mat · the Edition Archive view · the Restock Radar (R3)

**Why this order:** Phase 1 delivers the FR-2 contract on its own — a book page that answers in five seconds — which is the product's core promise and its hardest acceptance criterion. Phase 2 adds the depth that makes it worth returning to. Phase 3 is the revenue path. Phase 4 is the operational path, and it is deliberately last because the shop can keep working by phone until it lands.

## UX Consistency Patterns

### Button Hierarchy

**When to Use:** every interactive action on every surface, public and admin.

**The rule:** *one primary action per surface.* If a screen seems to need two, the screen is wrong — not the hierarchy.

**Visual design** — three levels, and only three:

| Level | Treatment | Usage | Example |
|---|---|---|---|
| **Primary** | Filled `brand-500`, white label, 2px radius | The one action the screen exists to enable | «اطلبه الآن» |
| **Secondary** | Transparent, 1px `brand-500` border, `brand-700` label | A genuine alternative, not a lesser version of the primary | «انظر داخله» |
| **Tertiary** | Text link, `ink-muted`, underline on hover | A fallback, a utility, a way out | «طباعة وصل الإرسال», the shop phone |

**In the thumb bar:** primary «اطلبه الآن» full-width (56px) · secondary «انظر داخله» · tertiary the shop phone as a `tel:` link. **In the admin:** the state buttons are their own pattern (see below) and never compete with a maroon primary — the Order Card advances states, it does not sell.

**Behavior:** hover `brand-700`, active `brand-900`, both ≤200ms. A pressed button shows `active` immediately (no transition delay). Disabled buttons are never shown where a fallback exists — they are replaced by the fallback action.

**Accessibility:** a native `<button>` for actions, an `<a>` for navigation. Minimum 44×44px, 56px in the thumb bar and the admin. Every button has an Arabic accessible name that describes the outcome («اطلب هذا الكتاب», not «زر»). Focus ring: 2px `ink` with 2px offset — never the brand colour alone.

**Variants:** `size` (sm 36 / md 44 / lg 56) · `full-width` · `with-icon` (icon precedes the label in reading order — in RTL, the icon sits on the right).

---

### Feedback Patterns

**When to Use:** whenever the system responds to something the person did.

**The rule:** *honesty over reassurance.* Feedback states what happened, including when what happened is bad news.

**Visual design** — one grammar, four tones, each with an icon, an Arabic label, and never colour alone:

| Tone | Treatment | Usage |
|---|---|---|
| **Success** | `stock-available` green, check icon | Order request received; a state advanced; a scan watermarked and accepted |
| **Info** | `brand-500` maroon, info icon | The "we'll call you" reassurance; the cart item count |
| **Warning** | `stock-on-order` amber, triangle icon | A stale order (>4 working hours); "on order, not yet here"; a reversible warning |
| **Danger** | `stock-out` red, cross icon | A failed upload; a rejected file; a cancelled order |

**Behavior:**
- **Toasts are for transient confirmations only** — the cart count, "the order was sent". They auto-dismiss in 4s and never carry the only copy of something important.
- **Persistent feedback lives in the record.** An order's state change leaves a timestamped `StateStamp` in the Order Card, not a toast that vanishes. The principle: *nothing depends on memory.*
- **Errors state the cause and the next step.** «الملف أكبر من 15 ميغابايت. صوّره من جديد أو اختر ملفًا أصغر.» — never a code, never a stack trace, never «حدث خطأ».
- **The order confirmation is the important one:** «طلبك أُرسل. سنتصل بك اليوم على الرقم 06 XX XX XX XX.» — an explicit promise of a human call, with the number visible. This is the moment DR-4 is honoured or broken.

**Accessibility:** `aria-live="polite"` for confirmations and the cart total; `role="alert"` for errors; `aria-atomic` on the confirmation. Every toast is also rendered in a visually-hidden live region, so a screen-reader user is told what a sighted user sees. No information is conveyed by a toast alone.

---

### Form Patterns

**When to Use:** the checkout, the admin's quick-add row, the book form, the contact forms.

**The rule:** *no ceremony, no surprises.* The form asks only for what it needs, never validates while the visitor is still typing their name, and never loses what was typed.

**Visual design:**
- **Visible labels above fields** — never placeholder-as-label. Arabic, in `label` size (13px), `ink-muted`.
- Fields are 48px tall, 1px `frame` border, 2px radius, `paper` ground. Focused: 2px `ink` border (not a brand glow).
- **One column, always** — even on desktop. A two-column form in RTL is a trap.
- Error text appears **beneath the field** in `danger`, 13px, with the field's border switching to `danger` and an icon at the inline-start edge.

**Behavior:**
- **Validate on blur, re-validate on submit.** Never per-keystroke for text fields.
- **The one exception is the phone number**, which gets a live *format hint* while typing (not an error): «06X XX XX XX» as a hint, an error only if the number is genuinely unusable on submit. A wrong phone number means a silently lost order — this is the one field worth watching.
- **Never clear a field on error.** The visitor's work is preserved; the error appears beneath it.
- **Submit is never disabled.** An invalid form is submittable so the visitor sees what is wrong, rather than wondering why the button does nothing.
- **The submit button shows a busy state** («جارٍ الإرسال…») and is the only thing disabled during submission.
- **A failed submit preserves every field** and scrolls to the first error.

**Accessibility:** every input has a `<label>` bound by `id`; errors are bound with `aria-describedby` and `aria-invalid="true"`; the first error receives focus on submit. Required fields are marked with the word «مطلوب» in the label, not an asterisk alone. `autocomplete` is set correctly (`tel`, `name`, `address-level2` for the city) so the phone autofills on a real phone.

---

### Navigation Patterns

**When to Use:** every page that is not the home page.

**The rules:**
- **The header is quiet and constant:** logo/seal (start), search field, cart badge, phone number. Five items, unchanged across the site — the legacy's restraint, kept.
- **The breadcrumb is the legacy's pink breadcrumb**, retained and RTL-mirrored. It carries the legacy's path structure so SEO and muscle memory both survive.
- **The thumb bar is the only fixed element** on a book page. Nothing else is fixed; the header scrolls away.
- **One tap back from the answer** — successor links, related editions, and shelf entries resolve in a single hop, never "go back to search".
- **The home page is reached from the logo**, and nothing else duplicates that affordance.

**Visual design:** a 56px header on mobile, `paper` with a `frame` bottom border; the breadcrumb in 12px `ink-faint` with the current page in `brand-700`; the cart badge as a maroon count bubble that is `aria-hidden` with the count announced in the button's label.

**Behavior:** the search field expands to full width on tap (mobile) rather than opening a modal; on desktop it is always visible. The cart badge appears only when the count is > 0 — never an empty bubble.

**Accessibility:** `<nav>` landmarks with distinct Arabic labels («التنقّل الرئيسي», «مسار الصفحة»); the header's phone link announces «اتصل بنا: 05 22 83 33 99»; skip-to-content link as the first focusable element.

---

### Overlay & Modal Patterns

**When to Use:** the three full-screen surfaces (JacketPairViewer, SummaryReader, CartSheet) and any confirmation.

**The rules:**
- **Overlays never trap the page without an exit.** Every overlay closes by Escape, by an explicit close control, and by the platform gesture (swipe-down for the cart sheet).
- **Every overlay restores what it displaced** — the exact scroll position and the focus on the element that opened it.
- **Focus moves in, focus comes back.** On open, focus moves to the overlay's first meaningful control (not the close button); on close, it returns to the trigger.
- **The overlay is one surface, not a page.** No navigation inside it, no address-bar change, no back button.

**Visual design:** full-screen on mobile (100dvh, respecting the safe area); on desktop, the cart sheet docks as a right-side sheet in RTL and the viewers centre over a dimmed page. The dim is `rgba(26,26,26,.6)` — enough to separate, not enough to hide.

**Accessibility:** `role="dialog"`, `aria-modal="true"`, focus trapped, the background made `inert`. Each overlay has an Arabic title bound via `aria-labelledby`. The jacket-pair viewer's counter announces «الصورة ٢ من ٣»; the reader announces «الصفحة ٤ من ٢٤».

**Variants:** `full-screen` (viewers, reader) · `bottom-sheet` (cart, ~85% height with a drag handle) · `confirm` (rare, and never for destructive one-tap actions like advancing an order state).

---

### Empty & Loading States

**When to Use:** every list, search result, cart, shelf, and ledger.

**The rules:**
- **An empty state is a page, not a gap.** It always states what happened, then offers a way forward.
- **A loading state never changes the layout.** Skeletons match the final geometry exactly.
- **Never a spinner where the content is known.** If the data is in the HTML (it is — everything public is prerendered), there is no loading state at all.

**Visual design — the four empty states:**

| Context | States | Way forward |
|---|---|---|
| **Search** | Echoes the query: «لا نتائج لـ "القانون الجنائي"» | Three category links + a browse CTA (FR-6) |
| **Shelf (FR-32)** | «لا إصدارات جديدة في الثلاثين يومًا الأخيرة» | A browse CTA to the full catalog |
| **Cart** | «سلّتك فارغة» | «تصفّح الإصدارات» — never a disabled checkout button |
| **Ledger** | «لا توجد طلبات اليوم» | The quick-add row is still there, ready |

**Behavior:** skeletons use `paper-tint` blocks at the exact size of the content they replace; a shimmer is optional and must be disabled under `prefers-reduced-motion`. The empty state's copy is specific — it names the reason, not just the absence.

**Accessibility:** the empty region is a `role="status"` region announced on load («لا نتائج») so a screen-reader user knows the page finished. Skeletons are `aria-hidden`; the loading state is announced once via `aria-busy`, not per element.

---

### Search & Filtering Patterns

**When to Use:** the header search field, the search results page, and the catalog's stock filter.

**The rules:**
- **Results are grouped by legal structure** — the code, its commentaries, related doctrine (FR-6). Each group is labelled. A flat ranked list is the failure mode; the attorney needs to see the structure of the law, not a score.
- **Search is exact-match Arabic** (v1), so the empty state must help reformulate rather than scold.
- **The legacy's 9-field search form is retired.** The header field is one field. The legacy's filters become a chip row on the results page, applied post-search.

**Visual design:** the header field expands to full width on tap (mobile), always visible on desktop. The results page groups each with a heading in Naskh `h2` and a count («٣ نتائج»), the groups separated by 32px of space and a hairline. Filter chips sit above the results in a single horizontally-wrapping row, each removable with a clear affordance.

**Behavior:** submitting the header field navigates to the results page with the query in the URL (shareable, crawlable). Filters are applied client-side to the already-rendered set, with the result count updating live. The search field keeps its value when returning to it.

**Accessibility:** the field has a visible Arabic label («ابحث عن كتاب أو قانون»); the results region is a `role="search"` landmark; each group is a `<section>` with a heading; the result count is announced via `aria-live="polite"` as filters change; chips are real buttons with an accessible name including the removal («أزل فلتر: متوفر»).

---

### Pattern Integration with the Design System

**How the patterns sit on the components.** Every pattern above is implemented *through* the step-11 components, not beside them. The button hierarchy is the `cta` classes on `ThumbBar`, `RecordBlock`, and `OrderCard`; the feedback grammar is the `StockChip` variants plus the Radix `Toast`; the form rules are React Aria `TextField` wrapped in our field styling; the overlay rules are Radix `Dialog` underneath our three custom surfaces.

**Custom pattern rules — the five that are ours specifically:**

1. **One primary action per surface.** Review-blocking.
2. **Every dead end carries a next step.** A stock state, an edition state, an empty result, and a 404 all name what to do next. A page that says "no" without saying "instead" is a bug.
3. **State changes leave a stamp, never just a toast.** The order's state lives in the Order Card, permanently and timestamped.
4. **No physical-direction utilities, anywhere.** Logical properties only.
5. **No library CSS and no themed provider.** Radix and React Aria are headless; our tokens are the only source of style.

**Consistency without rigidity:** the patterns define *behaviour and hierarchy*; they leave the *visual expression* to the token file. A stock chip's colour may change next year; the rule that it must carry a label and a next step does not.

## Responsive Design & Accessibility

### Responsive Strategy

**The governing principle:** *the reference viewport defines the truth.* 360×640 is where the FR-2 contract must hold with no scroll. Every other breakpoint is an **enhancement of the reference layout, never a different design.** A book page at 1440px is the same four tiers, given more room; it is not a different page. This keeps one DOM, one component set, and one set of rules — and it makes the hard case (the cracked 2016 Android) the case we design for, not the case we squeeze in.

**Mobile (320–639px) — the reference, and the primary design target**
- Single column; 16px gutters; 4px spacing base
- The four tiers stack in order: Identity → Currency → Facts → Action
- The thumb bar is fixed at the bottom, respecting `env(safe-area-inset-bottom)`
- The card grid is 2-up at 360px
- The jacket-pair viewer and summary reader are full-screen
- The cart sheet docks to the bottom at ~85% height

**Small mobile (320–359px)** — the floor. The layout must hold at 320px with no horizontal scroll (WCAG 1.4.10). The cover shrinks first, never the facts.

**Tablet (640–1023px)**
- 3-up card grid; 24px gutters; the description panel gains a wider measure (still capped at 60–70 characters — a wider measure would hurt Arabic readability, not help it)
- The jacket-pair viewer centres over a dimmed page rather than going full-screen; the summary reader keeps its full-screen treatment, because reading is reading
- The cart sheet becomes a side sheet docked to the inline-end (left in RTL)
- **The admin's home territory:** the Ledger's list and the Order Card sit two-up at 1024×768 landscape

**Desktop (1024px+)**
- **The book page becomes two columns:** the start (right) column holds the cover and the fact tiers; the other holds the description and related works; the thumb bar becomes a **sticky action rail** on the start side. The DOM order is unchanged — only the layout reflows — so the reading order and the mobile contract are both untouched.
- 4-up card grid; a 12-column grid; 1200px max content width; 24px gutters
- The header gains the persistent search field and the phone link as text

**What desktop deliberately does NOT get:** no side navigation rail (the site is a catalog, not an app), no hover-revealed actions (the cover image must be tappable on every device), no wider measure for Arabic body copy, and no extra columns that would push the price further from the eye.

---

### Breakpoint Strategy

**Mobile-first, content-driven.** Every layout is authored for 360px and enhanced upward; media queries are `min-width` only. A breakpoint exists because the content needs it, not because a framework shipped it.

| Breakpoint | What changes | Why |
|---|---|---|
| **320px** | Baseline floor; the cover shrinks first | The narrowest supported width (WCAG 1.4.10) |
| **400px** | The book page's cover-and-facts row becomes a 2-up micro-grid | Below 400px the cover and the facts must stack; at 400px they sit side by side, gaining the price to the eye |
| **640px** | Card grid 2-up → 3-up; gutters 16 → 24px | Three covers fit a tablet row without the titles truncating |
| **768px** | Admin Ledger becomes two-up; cart sheet docks to the side | The counter tablet's working width |
| **1024px** | The book page becomes two columns; the thumb bar becomes a sticky action rail; card grid 4-up | The PRD's desktop threshold; where extra space finally buys something real |
| **1280px** | Content width caps at 1200px | Beyond this the Arabic measure would exceed comfortable reading length |

**Rules:**
- **The FR-2 contract is verified at 360×640 and at every larger breakpoint** — it never regresses on the way up.
- **No breakpoint removes information.** A wider screen may reveal more; it may never hide a fact that a narrower one shows.
- **Touch targets never shrink on larger screens** — they only grow. Desktop hover supplements a tap; it never replaces it.
- **The 360px reference governs component sizing.** If a component needs to be smaller than the 4px base spacing to fit, the component is wrong, not the spacing.

---

### Accessibility Strategy

**Compliance level: WCAG 2.1 AA** — fixed by NFR-14, not a choice. Zero critical automated-scan violations on all public routes per release, plus a manual keyboard and Arabic screen-reader pass on home, book, author, checkout, and ledger pages.

**Dignity includes screen-reader users.** An Arabic-speaking reader using a screen reader is exactly as entitled to the five-second answer as someone with sight. This is DR-5's language duty extended to assistive access, and it is why the Arabic screen-reader pass is written into the requirement rather than treated as a nice-to-have.

**Contrast (verified, from step 8):** `#BE1348` on paper **6.22:1** (AA) · ink **17.40:1** (AAA) · ink-muted **8.86:1** (AAA) · ink-faint **5.33:1** (AA) · stock-available **6.57:1** · stock-on-order **5.02:1** · stock-out **7.80:1** · brand-700 **8.09:1** (AAA) · brand-900 **10.85:1** (AAA). **`frame` (#E8E9EB, 1.21:1) is decorative only** — never a meaning-bearing divider, never text.

**Never colour alone.** Every stock state, edition badge, and order state pairs its colour with an Arabic label and an icon. A visitor who cannot distinguish the hues still reads the truth (WCAG 1.4.1). This was designed in from the start — it is why the `StockChip` has a label variant at all.

**Keyboard:**
- Every interactive element is reachable and operable by keyboard, in a logical order
- The skip-to-content link is the first focusable element on every page
- Focus is always visible: a 2px `ink` ring with a 2px offset — never `outline: none` without a replacement, and never the brand colour alone
- Focus order follows the RTL reading order; a mirrored visual with a broken logical order is a broken screen reader order
- Radix and React Aria supply the keyboard mechanics for every primitive we borrow

**Screen reader (Arabic):**
- The document is `<html lang="ar" dir="rtl">`; French metadata carries `lang="fr" dir="ltr"` on its own element
- Every interactive element carries an Arabic accessible name that describes the outcome («اطلب هذا الكتاب», not «زر»)
- The `StockChip` announces its full state («نفدت — طبعة 2024 متوفرة»)
- The Edition Passport announces the edition lineage as one coherent string, not as disconnected fragments
- `aria-live="polite"` on the cart count, the running total, the search result count, and the order confirmation; `role="alert"` on errors
- The order confirmation is `aria-atomic` — it is read as one complete promise, not a fragment

**Touch targets:** ≥ 44×44px everywhere; **≥ 56px in the thumb bar and the admin** (a tablet on a busy counter, fingers in motion). Spacing between adjacent targets ≥ 8px.

**Reflow and zoom:** the layout holds at 320px width and at 200% zoom with no horizontal scrolling (WCAG 1.4.10) — a real risk on a fixed-height, no-scroll book page, and the reason the four tiers use flexible heights rather than hard pixels.

**Motion:** all transitions ≤ 200ms; everything disabled under `prefers-reduced-motion`. No parallax, no auto-advancing carousel, no entrance animation on above-fold content.

**Forced colors (Windows High Contrast):** supported. Borders switch to `CanvasText`, backgrounds to `Canvas`, and the stock and edition states — which lean on colour — fall back to their labels and icons, which already carry the meaning independently.

**The three custom overlays** (JacketPairViewer, SummaryReader, CartSheet) follow the WCAG 2.1 dialog pattern: `role="dialog"`, `aria-modal="true"`, focus trapped, Escape closes, the background made `inert`, and **focus and scroll position restored to the trigger on close.**

**The WYSIWYG description is an accessibility surface, not just a security one.** The sanitiser strips `script`, `style`, event handlers, `iframe`, `object`, and inline `style`; output is scoped to a `.book-description` container so no rule escapes into the page (NFR-10, NFR-14).

---

### Testing Strategy

**Responsive testing**
- **Three reference devices per release** (NFR-15): a 2016-era Android (the median customer, not an edge case), a modern Android, and a recent iPhone. The 2016 Android is the device that breaks the design if anything will.
- The 1024×768 counter tablet, in both portrait and landscape, for the admin
- The browser matrix (NFR-15): Android 6+ Chrome, iOS 12+ Safari, and the latest two of desktop Chrome, Firefox, Safari, Edge
- **Real-device network testing** on a throttled 3G profile — the FR-2 field-by-field check at 360×640 with a cold cache, asserting: all nine elements above the fold, first view ≤ 1 MB, LCP ≤ 2.5s

**Accessibility testing**
- **Automated:** axe-core (or equivalent) on every public route, zero critical violations as a release gate (NFR-14)
- **Manual keyboard pass:** tab order, focus visibility, focus restoration after each overlay, and skip-link behaviour — on home, book, author, checkout, and ledger
- **Arabic screen-reader pass:** VoiceOver (iOS Safari) and TalkBack (Android Chrome) on the same five pages. Arabic, not English. This is the pass most projects skip and the one NFR-14 names explicitly.
- **Reflow test:** 320px width and 200% zoom, no horizontal scroll
- **Forced-colors check:** Windows High Contrast on one route
- **Colour-blindness simulation:** the stock and edition states must remain unambiguous — a non-colour check, since the labels already carry the meaning

**User testing**
- Five users from the PRD's personas — Youssef (law student), Maître Benkirane (attorney), Haj Larbi (bookshop owner), and two from the shop team — walking the five journeys from step 10
- Include at least one screen-reader user in the round, if reachable. If not, the manual Arabic screen-reader pass is the substitute, and it is not optional.
- The success moments from step 7 are the acceptance lens: J-1 (five seconds), J-2 (the successor tap), J-3 (the human close), J-4 (the five-minute edition), J-9 (the surviving Google click)

**Performance regression**
- Lighthouse CI on home, catalog, and the 10 most-visited book pages, mobile, weekly in production (NFR-1) — ≥ 90
- A network-capture check of the ≤ 1 MB first view on the same 10 pages (NFR-2)
- **A component-budget check:** any new component that pushes the above-fold payload past its budget is a release blocker, not a warning

---

### Implementation Guidelines

**Responsive development**
- Mobile-first authoring; `min-width` media queries only
- `rem` for type and spacing; `%` and `fr`/`grid` for layout; `px` only for hairline borders and fixed-aspect-ratio media frames
- **Logical properties everywhere** — `ms-`/`me-`, `ps-`/`pe-`, `text-start`/`text-end`, `inset-inline-start`. No `ml-`, `pr-`, `left-`. A physical-direction utility is a review-blocking bug.
- `dvh` for full-screen overlays (not `vh`, which breaks under mobile browser chrome); `env(safe-area-inset-*)` for the thumb bar
- Images: `srcset`/`sizes`, WebP with a JPEG fallback, `loading="lazy"` below the fold only, and `width`/`height` set so nothing shifts
- Fonts: self-hosted, subset, `font-display: swap`, preloaded for the two above-fold weights, ≤ 45 KB for the above-fold font payload
- The above-fold payload is HTML + CSS + the cover image — no framework runtime, no blocking script

**Accessibility development**
- Semantic HTML first; ARIA only where semantics cannot express the meaning
- Every image has meaningful `alt` text; decorative images are `alt=""`
- The document is `lang="ar" dir="rtl"`; French content carries its own `lang`/`dir`
- Labels bound by `id`; errors bound with `aria-describedby` and `aria-invalid`
- Focus management is explicit at every overlay boundary: move in, trap, restore
- The description sanitiser runs server-side on render, with an allow-list — and is unit-tested against a fixture of known XSS payloads
- Every component ships with an Arabic string table (NFR-18), never inline literals

**RTL development**
- The RTL build is the primary build. LTR is not a supported variant — there is no LTR audience for this site.
- The admin is Arabic RTL too (step 10's decision), so the same logical-property discipline applies throughout
- Mixed-direction content is explicit: Latin and French strings get `dir="ltr"` on their own element, and never get truncated mid-word

**Print development**
- A print stylesheet for the packing slip and the Edition Passport (step 10's decision)
- Print output drops the chrome (header, thumb bar, cart badge) and keeps the record: the Passport renders as a bordered monochrome document with the seal in black on white, and the packing slip lists items, the total, and the shop's contact details

**Review checklist (blocking)**
1. No physical-direction utilities
2. No library CSS or themed provider
3. No inline literals in components
4. Contrast verified against the token set
5. Keyboard reachable, visible focus, no traps
6. RTL-safe — no hardcoded left/right in markup or CSS
7. Above-fold budget unchanged
8. No `outline: none` without a replacement

