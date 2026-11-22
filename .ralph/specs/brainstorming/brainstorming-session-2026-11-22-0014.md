---
stepsCompleted: [1, 2, 3, 4]
inputDocuments: []
session_active: false
workflow_completed: true
session_topic: 'Rewrite of www.daralafak.com — modern, mobile-first catalog + order-request platform (React + FastAPI + SQLite on a cheap VPS) for Dar Al Afak, Morocco's leading Arabic law-book publisher'
session_goals: 'Customer-facing features; back-office & order workflows; tech & architecture validation; design direction (impeccable-skill quality bar)'
selected_approach: 'progressive-flow'
techniques_used: ['Role Playing', 'What If Scenarios (partial)', 'Mind Mapping', 'Decision Tree Mapping']
ideas_generated: [31]
context_file: ''
---

# Brainstorming Session Results

**Facilitator:** BMad
**Date:** 2026-11-22

## Session Overview

**Topic:** Rewrite of **www.daralafak.com** — the digital catalog of Dar Al Afak (edits & distributes ~90% of Morocco's Arabic law books, 10% other titles) — replacing the 2019 plain HTML/CSS + jQuery + Django 2.0 site with a modern stack: **React + FastAPI + SQLite** hosted on a cheap DigitalOcean VPS. New capability: **cart and order requests without online payment** — staff get notified and contact the customer to prepare the order. Design quality bar: the **impeccable skill** (modern UI that doesn't read as AI-generated). Must preserve: SEO strength (meta tags), mobile-majority audience, book descriptions/metadata/front-back cover images/scanned summary PDFs, and author/classification/book data management.

**Goals:**
1. **Customer-facing features** — browsing, search, discovery, cart, and order-request UX
2. **Back-office & workflows** — order handling, catalog management, admin experience for non-technical staff
3. **Tech & architecture** — validate React/FastAPI/SQLite/VPS choices, SEO strategy, migration from Django 2.0
4. **Design direction** — what the new site should look and feel like for a mobile-majority Arabic audience

### Context Guidance

_No external context file loaded. Session grounded in the owner's description of the existing site: vitrine/catalog without e-commerce, SEO-friendly meta tags, majority of visitors on mobile, downloadable scanned summary PDFs. Live-site review declined — description deemed sufficient._

### Session Setup

_Fresh session started 2026-11-22. Scope confirmed with the owner across the four goal areas above; AI-age opportunities not selected as a session goal. Facilitator will rotate creative domains (customer UX → back-office → tech → design) to avoid semantic clustering._

## Technique Selection

**Approach:** Progressive Technique Flow
**Journey Design:** Systematic development from exploration to action

**Progressive Techniques:**

- **Phase 1 - Exploration:** Role Playing (stakeholder perspectives) for maximum idea generation, rotating creative domains every ~10 ideas to avoid clustering
- **Phase 2 - Pattern Recognition:** Mind Mapping for organizing insights into themes
- **Phase 3 - Development:** SCAMPER Method for refining concepts
- **Phase 4 - Action Planning:** Decision Tree Mapping for implementation planning

**Journey Rationale:** The session spans four distinct goal areas (customer-facing features, back-office workflows, tech & architecture, design direction), so Phase 1 uses Role Playing to generate ideas from inside real stakeholders' heads — law students, attorneys, librarians, the owner, warehouse staff — keeping ideas grounded in real usage rather than feature-list thinking. Mind Mapping then clusters the raw mass into the four goal areas plus emergent cross-cutting themes. SCAMPER systematically develops the strongest clusters, and Decision Tree Mapping converts final concepts into a phased implementation plan with an MVP cut line that respects the cheap-VPS constraint.

## Technique Execution Results

### Phase 1: Role Playing — Expansive Exploration

**Role 1 — The Law Student (Youssef, 23:10, Rabat, mobile, exam tomorrow):**

- **[Customer UX #1]: First Five Seconds**
  _Concept_: On mobile, a book page must answer "what is this book and can I get it" instantly — title, cover, availability, and a clear order path above the fold, loading fast on a weak 3G connection.
  _Novelty_: Treats the phone viewport as the only viewport; desktop becomes the afterthought, reversing the 2019 site's priorities.

- **[Customer UX #2]: Taste Before You Ride**
  _Concept_: Promote the scanned summary PDF from a buried attachment to a first-class "look inside" feature — the student judges the book before committing to a 90-minute bus ride to the bookstore.
  _Novelty_: Leverages an asset Dar Al Afak already owns (scanned summaries) as the stickiest hook on the site.

- **[Customer UX #3]: The 23:12 WhatsApp Moment**
  _Concept_: Design book pages to be shared — WhatsApp share affordances and clean OpenGraph cards (cover + title + author in Arabic) so links unfurl beautifully in chat.
  _Novelty_: Turns students into the distribution channel; the site spreads through class group chats instead of paid ads.

**Role 2 — The Practicing Attorney (Maître Benkirane, Casablanca, exact intent, 15 minutes between meetings):**

- **[Customer UX #4]: The Edition Passport**
  _Concept_: Every book page carries edition number, print date, and a visible "supersedes the 2018 edition" line — optionally a short "what changed" editor's note.
  _Novelty_: Turns a trust question currently resolved by phone calls into an on-page fact; potentially THE differentiating feature for a Moroccan legal audience.

- **[Customer UX #5]: Sniper Search**
  _Concept_: Search that understands legal structure — query "شغل" and get the code itself, its commentaries, and related doctrine grouped by type rather than a flat list.
  _Novelty_: Designed for intent-driven arrivals (deep links from Google) rather than browse-heavy sessions.

- **[Customer UX #6]: Zero-Friction Office Order (WhatsApp checkout)**
  _Concept_: The cart's final step produces a structured, prefilled WhatsApp message — books, quantities, office details — sent to the shop; staff reply with confirmation and invoice.
  _Novelty_: Meets Moroccan business where it actually runs; collapses checkout ceremony into one tap in a channel staff already monitor.

- **[Customer UX #7]: SEO Edition Snippets**
  _Concept_: Structured metadata so Google snippets show edition/print date — an outdated SERP description kills the click before it happens.
  _Novelty_: SEO treated as an edition-currency problem, not just keywords.

**Key domain insight from the owner:** Dar Al Afak's customer base is not only end-readers — a large share of sales goes to **librairies (bookshops) across the whole country**, making B2B resellers a first-class stakeholder alongside retail visitors.

**Role 3 — The Provincial Bookstore Owner (Haj Larbi, Oujda, restocks twice a month):**

- **[Customer UX #8]: Stock Honesty**
  _Concept_: Honest availability on every title — available / out of stock / out of print — plus, for superseded editions, a direct link to the current successor ("superseded by the 2024 edition →"). Resellers and lawyers plan around truth; silent non-delivery destroys trust.
  _Novelty_: Availability transparency as a sales feature; the superseded-link turns an old edition page from a dead end into a one-tap upsell to the new book.

- **[Customer UX #8b]: The Edition Archive**
  _Concept_: Past editions stay visible and searchable, clearly marked superseded — because a case filed in 2019 may need the code *as it stood in 2019*. The catalog becomes a legal timeline, not just a shop shelf.
  _Novelty_: Treats superseded editions as an asset (legal-historical value for practitioners) instead of clutter to delete — few publishers exploit this.

- **[Customer UX #9]: The Restock Radar**
  _Concept_: A simple "what's new since you last looked" surface — new editions, reprints, new commentaries — so resellers peek, see what changed, and pick up the phone to order.
  _Novelty_: Creates orders instead of just receiving them; the site becomes a sales trigger, not a passive catalog.

- **[SCOPE DECISION — Rejected]: Reseller accounts, negotiated discounts, wholesale price mirrors**
  _Rationale_: Owner's call — B2B account machinery (per-shop pricing, login, terms) would make the site heavy. Resellers will just peek at the catalog and order by phone/WhatsApp like everyone else. **KISS.** This is a firm constraint for the whole rewrite.

- **[Customer UX #10]: The Gulf Welcome Mat**
  _Concept_: Buyers from Gulf states already call about books — put a visible, reassuring signal on the site: "We ship to the GCC" with a short how-to-order-abroad note (WhatsApp/email, shipping quoted per order, bank transfer).
  _Novelty_: International demand exists today via phone but the site is silent about it; a tiny static page converts latent demand into orders at near-zero build cost.

**DOMAIN TRUTH (owner's correction):** Each book is a **unique edition** — same-title books are separate catalog entries differing by edition year. There is no "reprint/restock of the same book"; a new edition is a new book. Stock states simplify to **available / out of stock / out of print**, and an old edition may link to its successor ("superseded by the 2024 edition").

**Role 4 — The Owner & His Secretary (the real admin users — they enter books, authors, categories, editions, dimensions, scanned summaries, front+back covers):**

- **[Back-office #11]: The Edition Stack**
  _Concept_: A title is a stack of editions, not a flat row. Entering the 4th edition becomes "clone the 3rd": bump edition number, shoot new covers, attach new summary scan, tick "supersedes previous".
  _Novelty_: Cuts the most common data-entry chore in a law publisher's life to ~2 minutes, and simultaneously powers the Edition Passport feature for attorneys.

- **[Back-office #12]: The Jacket Pair**
  _Concept_: Front + back covers are one logical asset — a "jacket". Phone flow: shoot front, flip, shoot back, done. No file naming, no folder paths, no image tools.
  _Novelty_: Mirrors the physical object in the admin's hand instead of the filesystem's logic.

- **[Back-office #13]: The Scanner Bridge** *(corrected — capture already happens on the office printer's flatbed)*
  _Concept_: The scanner isn't the bottleneck — the handoff after scanning is. So the site meets the printer where it outputs: drag-and-drop the scan straight into the book being edited (from the printer's output folder or email), server-side cleanup (crop/contrast) and watermark applied automatically on ingest. Phone camera remains a fallback only for quick warehouse captures of new arrivals before official scans exist.
  _Novelty_: Removes the rename/find/attach ceremony around an already-working scanning workflow instead of inventing a new capture process.

- **[Back-office #14]: Autocomplete-first Relations**
  _Concept_: Authors and categories are autocomplete-first fields; "create new" is the exception path. Recurring law professors, codes, and classifications get reused, never retyped.
  _Novelty_: The catalog becomes self-reinforcing — the more books entered, the faster future entry becomes.

- **[Back-office #15]: Arabic-first Forms**
  _Concept_: RTL data-entry forms that handle Arabic + French legal terminology gracefully — the staff's actual keyboard reality in Moroccan legal publishing.
  _Novelty_: The maintainers' native input flow becomes the primary UX rather than a localization afterthought.

- **[Back-office #16]: The Zero-Nephew Metric**
  _Concept_: Admin success is measured by one number — how many times per month the owner must call his developer nephew. Every admin design decision gets judged against it.
  _Novelty_: An emotional constraint (owner independence) converted into the guiding design metric for the entire back-office.

**Role 5 — The Warehouse Clerk (Mohcine) and the true shipping reality (team of 3: the boss, Chafika the secretary, Mohcine):**

- **[Back-office #17]: The Order Card**
  _Concept_: One screen per order — items, quantities, customer name + phone, per-line stock state. Three taps of truth: contacted → prepared → done (plus cancelled). No enterprise status machinery.
  _Novelty_: The state machine matches how a 3-person shop actually thinks, not how software thinks.

- **[Back-office #18]: Tap-to-Act**
  _Concept_: The customer's phone number is a `tel:` link; another tap opens WhatsApp with the order referenced. Nobody ever retypes a number.
  _Novelty_: Turns the order list into a dialing/WhatsApp panel — the site as a phone-call preparation tool, matching how orders actually complete in Morocco.

- **[Back-office #19]: The Parrot Notification**
  _Concept_: An order announces itself everywhere it matters — sound on the shop tablet, WhatsApp message, email. Orders silently landing in an unwatched inbox = discovered days later = angry lawyers.
  _Novelty_: Notification design as the difference between the feature living or dying in a shop with no dedicated "ops" person.

- **[Back-office #20]: The Human Carrier Table**
  _Concept_: Shipping is a per-order human judgment call — SDTM partner, the boss's Volkswagen Caddy, or Mohcine's scooter. So the checkout asks only name, phone, city/address, and a free note; no carrier picker, no shipping calculator. Staff write their own "how we'll ship it" note on the Order Card.
  _Novelty_: The site refuses to automate what three humans with judgment do better; it just hands them the order, complete and legible.

- **[Back-office #21]: The Three-Person Rule**
  _Concept_: The admin is designed for exactly three users — boss, secretary, warehouse — each wearing multiple hats (Chafika: calls + warehouse + socials; Mohcine: shipping + socials). One shared order list, at most two logins, no roles/permissions machinery.
  _Novelty_: Trust IS the permission system; RBAC deliberately rejected as over-engineering.

- **[Back-office #22]: The New-Book Social Flywheel**
  _Concept_: New books are ALREADY published manually to Facebook/Instagram by Chafika and Mohcine — so make catalog entry generate the social post: jacket image + title + price + link, one tap to publish. The site becomes the source of truth; socials point back.
  _Novelty_: The data-entry event doubles as the marketing event; kills duplicated manual work and links the two real sales channels.

- **[Customer UX #23]: Phone Number as Identity**
  _Concept_: No customer accounts, ever. An order is name + phone (+ city/address). Returning customers are recognized by phone in the order list ("this number ordered twice before").
  _Novelty_: Formalizes the actual Moroccan retail reality — WhatsApp/phone is the customer relationship system.

### What-If Round — Domain Pivot (acquisition, channels, content, design)

**New business facts from the owner:** traffic arrives from Google, future **Meta ads**, and **forums/rented stands**; Dar Al Afak also **helps law professors and trainees write, design, and publish their books** (a publishing-services business line); a website book may be **published/managed by Dar Al Afak (its logo on the jacket) or by a third-party publisher**; orders will be managed **hybrid — website + WhatsApp together**.

- **[Acquisition #24]: The Stand QR Code**
  _Concept_: At rented forum stands, a poster with a QR linking straight to the new-books shelf — stand visitors scan instead of carrying paper; the same link serves future Meta ads as a matched landing page.
  _Novelty_: One deep link bridges all three traffic sources (search, social, physical stands) into the same "what's new" destination.

- **[Customer UX #25]: Publish-With-Us**
  _Concept_: The editing/publishing service for professors and trainees gets a first-class page — "we help you write, design, and publish your law book" — with a WhatsApp contact flow, examples of published works, and the process explained simply.
  _Novelty_: Surfaces an existing, invisible revenue line; positions the site as the home of Moroccan legal publishing, not just a bookshelf.

- **[Customer UX #26]: Author Pages**
  _Concept_: Professors get their own page — photo, bio, all their books and editions, shareable link. They promote THEIR page to students and colleagues; ego becomes the marketing engine.
  _Novelty_: Authors as voluntary ambassadors; every new author signup brings their audience for free.

- **[Data #27]: Publisher Attribution**
  _Concept_: Every book carries its éditeur: "Édité par Dar Al Afak" (jacket logo) vs "Distribué pour [X]" — honest credit, filterable, visible on the book page.
  _Novelty_: Makes distribution work visible and credible; strengthens the Dar Al Afak brand on its own titles.

- **[Orders #28]: The Dual-Channel Order Ledger**
  _Concept_: Website orders and WhatsApp orders converge into one Order Card list; staff can also add a phone/WhatsApp order manually with one button, so the ledger is the single truth of ALL sales regardless of channel.
  _Novelty_: The site never fights WhatsApp — it swallows it; "channel" becomes a field, not a silo.

- **[Content #29]: OCR the Reading Room**
  _Concept_: Use Arabic OCR (offline Tesseract `ara`, or a cheap vision API on the VPS) to turn the scanned summary PDFs into a real text layer — selectable, copyable, and searchable across the whole catalog: "search inside every summary". Phased: PDF viewer → text layer → cross-catalog search. Authenticated as the publisher's own scans — never AI-rewritten legal text.
  _Novelty_: Quietly builds the only free searchable Arabic legal-summary corpus in Morocco — a magnet for Google long-tail searches no competitor can match.

- **[Design #30]: Modern Arabic Dignity**
  _Concept_: Design direction locked — full RTL, best-in-class Arabic web typography (large, comfortable, scholarly), contemporary layout language — explicitly retiring the early-2000s feel of the current site. The test: beautiful on a cracked 2016 Android AND a Paris MacBook.
  _Novelty_: "Modern" and "dignified Arabic scholarship" pursued together instead of trading one for the other.

- **[Content #31]: The Filigrane Fortress** *(owner's strategic caveat on OCR)*
  _Concept_: Chafika and Mohcine invest heavy manual effort scanning covers and summaries — that work is a competitive asset. OCR'd text would let competitors copy it without effort, while images/PDFs can carry watermarks ("filigranes"). So: watermark every scan at upload time, and if/when OCR happens it stays an INTERNAL search index — search-inside works on the site, but raw text is never exposed or downloadable; the public artifact remains the watermarked PDF.
  _Novelty_: The moat without giving away the gold — full-text search visibility without copyable text.

## Idea Organization and Prioritization

### Mind Map — Thematic Organization (Mind Mapping, Phase 2)

**Theme A — Trust & The Edition** (the moat): Edition Passport, Stock Honesty + superseded links, Edition Archive, SEO Edition Snippets, Publisher Attribution.
_Pattern:_ The owner's domain truth — each book is a unique edition — becomes the site's core differentiator; no Moroccan competitor treats edition currency as a first-class feature.

**Theme B — The Mobile Reading Room** (the primary user): First Five Seconds, Taste Before You Ride, 23:12 WhatsApp share cards, Sniper Search, Modern Arabic Dignity.
_Pattern:_ The design target is dignity + instant loading on a weak 3G phone, not generic "modern web".

**Theme C — Orders Without Ceremony** (the new feature, Moroccanly): WhatsApp checkout, Phone Number as Identity, Human Carrier Table, Order Card, Tap-to-Act, Parrot Notification, Dual-Channel Order Ledger.
_Pattern:_ The site never fights WhatsApp — it swallows it; one ledger for web + phone + WhatsApp.

**Theme D — The Self-Running Catalog** (admin for three people): Edition Stack, Jacket Pair, Phone-as-Scanner, Autocomplete-first Relations, Arabic-first Forms, Three-Person Rule, New-Book Social Flywheel.
_Pattern:_ Entry friction is the enemy; the catalog entry event should double as the marketing event.

**Theme E — Beyond the Bookshelf** (demand creation): Restock Radar, Stand QR Code, Publish-With-Us, Author Pages, Gulf Welcome Mat, OCR Reading Room (now guarded by the Filigrane Fortress).
_Pattern:_ The business is bigger than the site admits — publishing services, Gulf buyers, and forum stands are invisible today.

**Cross-cutting truths:** KISS is constitutional (reseller machinery rejected); WhatsApp is the connective tissue of the whole business; the scanned summaries are Morocco's only free Arabic legal content — an unexploited moat, now protected by watermarks.

### Prioritization Results

- **All six themes matter** to the owner, so prioritization became **phasing** (Decision Tree cut line):
  - **First ship if only one:** the catalog — modern, trustworthy, mobile-first — with orders in a fast follow-up. Safe-relaunch strategy.
  - **Innovative-but-later:** OCR Reading Room (internal index only, watermarked public artifacts).
- **Deliberately rejected / deferred:** reseller accounts & negotiated discounts (heavy, KISS); AI-rewritten legal text (trust risk — OCR of authentic scans only).

## Release Plan (Decision Tree Mapping, Phase 4)

### Release 1 — "The Dignified Relaunch" (catalog first)

**Scope:** modern mobile-first Arabic UI (RTL, scholarly typography, fast on 3G, SSR/prerendered for SEO) · book pages with Edition Passport, stock honesty, superseded links, publisher attribution · author pages · WhatsApp share cards (OG meta) · frictionless admin (60-second entry, clone-to-new-edition, jacket pair, Scanner Bridge upload with watermarking, autocomplete relations, Arabic-first forms) · full data migration from Django 2.0.

**Next steps:**
1. Export & clean the 2019 data (books-as-unique-editions model: authors M2M, categories, editions, dimensions, scans, covers)
2. Design system + typography study (Arabic type pairing, RTL components) before any page is built
3. Stack: prerendered/SSR React (Next.js or similar) + FastAPI + SQLite; images/PDF as static assets with upload-time watermarking
4. URL/redirect map so existing Google rankings survive the relaunch (301s for every old book URL)
5. Train Chafika & Mohcine on the new entry flow; measure the Zero-Nephew Metric from day one

**Resources:** existing scans & covers (the team's asset library), small DigitalOcean droplet, WhatsApp Business number, the developer's React/FastAPI skills.
**Obstacles:** SEO migration risk (mitigated by the redirect map); 2019 data hygiene; Arabic full-text search quality in SQLite (FTS5 exact-match acceptable for v1); team adoption.
**Success metrics:** mobile Lighthouse ≥ 90; SEO parity or better within 3 months (impressions/clicks in Search Console); time-to-enter a new book < 5 minutes; nephew calls → 0/month; watermarked assets everywhere.

### Release 2 — "Orders Without Ceremony"

**Scope:** cart without accounts (client-side) · checkout = name + phone + city + note · WhatsApp-send option alongside the web form → one Order Ledger · Order Card with 3 states (contacted → prepared → done/cancelled) · Tap-to-Act (tel: + WhatsApp) · Parrot Notifications (tablet sound + WhatsApp + email) · manual order entry button for phone orders · printable packing slip · Gulf welcome-mat page.

**Next steps:** order data model (phone as identity, notes for carrier judgment); notification wiring to the shop's WhatsApp; a week of parallel running with phone orders before trusting it.
**Obstacles:** notification fatigue; orders arriving on both channels simultaneously (the ledger prevents double-handling).
**Success metrics:** orders/month arriving via the web channel; time from order to first contact; zero lost orders; Chafika's manual-entry usage (proves the ledger is the single truth).

### Release 3 — "Demand Creation & the Moat"

**Scope:** Restock Radar (what's new since your last visit) · New-Book Social Flywheel (entry generates the Facebook/Instagram post) · Stand QR posters · OCR internal search index (search-inside across summaries, raw text never exposed) · Publish-With-Us expansion · Meta ads landing alignment.

**Next steps:** validate Arabic OCR quality on real scans (Tesseract `ara` offline vs. cheap vision API); pilot search-inside on 50 books; measure Google long-tail impressions on summary pages.
**Obstacles:** OCR quality on aged scans; competitor copying (already neutralized by the Filigrane Fortress).
**Success metrics:** search-inside usage; long-tail organic growth; social post frequency (Chafika/Mohcine effort drop); stand QR scans.

## Session Summary and Insights

**Key Achievements:**
- 31 ideas across 5 themes, generated from inside 5 real stakeholder heads (student, attorney, bookshop owner, owner & secretary, clerk)
- The rewrite's identity crystallized: **not a shop with a catalog, but the trusted home of Moroccan legal publishing** — edition trust as the moat, WhatsApp as the connective tissue, dignity in Arabic typography as the look
- Three firm scope decisions: KISS for B2B (no reseller machinery), catalog-first release strategy, watermarks before OCR
- A release plan with a clear MVP cut line and per-release success metrics

**Session Reflections:**
The owner's corrections shaped the model more than any technique: "each book is a unique edition" simplified the data model and unlocked the Edition Archive; the 3-person team reality killed RBAC and carrier automation; and the scanning-effort caveat turned the OCR idea from a copy-risk into a protected moat. The strongest pattern of the session: **every time real business reality met a clever feature, the feature got simpler and sharper.**

## Session Completion

**Session closed:** 2026-11-22 · **31 ideas · 5 themes · 3 releases · 3 firm scope decisions**

### Recommended Next Steps

1. **Review** this document — it is the distilled session and the input to everything that follows
2. **Feed it into the BMAD planning pipeline:** create-brief → PRD (single-turn via `_bmad/lite/create-prd.md`) → architecture → epics/stories → sprint planning
3. **Hold the design bar high at implementation time** — the impeccable skill is the agreed quality standard for the Release 1 UI (Modern Arabic Dignity)
4. **Revisit deferred items** (OCR search-inside, reseller features, Publish-With-Us expansion) only after Release 2 metrics prove the order pipeline is trusted by the team
