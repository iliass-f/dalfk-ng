---
stepsCompleted: [1, 2, 3, 4, 5, 6]
inputDocuments: [_bmad-output/brainstorming/brainstorming-session-2026-11-22-0014.md]
date: 2026-11-22
author: BMad
workflow_completed: true
---

# Product Brief: dalfk-ng

<!-- Content will be appended sequentially through collaborative workflow steps -->

## Executive Summary

Dar Al Afak is Morocco's leading Arabic law-book publisher — it edits and distributes ~90% of the country's Arabic legal titles — yet its digital storefront, www.daralafak.com, is a 2019-era static catalog that cannot take an order, shows its age on the mobile screens where most visitors arrive, and hides the very assets that make the business unique. This project (dalfk-ng) is a complete rewrite: a modern, mobile-first, RTL-first catalog and order-request platform (prerendered React + FastAPI + SQLite on a single cheap DigitalOcean droplet) that preserves the site's hard-won Google rankings while adding cart and order-request capability without online payment — orders land in one ledger, and the three-person shop closes them by phone and WhatsApp the way Moroccan business actually runs.

More than a shop with a catalog, the rewrite positions the site as the trusted home of Moroccan legal publishing: edition trust as the moat, WhatsApp as the connective tissue, and dignity in Arabic typography as the look. The timing is now: the Django 2.0 + jQuery stack is end-of-life, the SEO-preserving migration window is open, and demand lines that already run by phone (Gulf buyers, publishing services, forum-stand traffic, coming Meta ads) are invisible on the current site. Three releases are planned: (1) The Dignified Relaunch — catalog, frictionless admin, and a complete migration of the existing data and media; (2) Orders Without Ceremony — the WhatsApp-native order pipeline; (3) Demand Creation & the Moat — restock radar, social flywheel, and a watermark-protected searchable summary corpus.

---

## Core Vision

### Problem Statement

Morocco's legal readers — law students, attorneys, librarians, and the bookshops across the country that stock them — depend on Dar Al Afak's catalog, but the 2019 site fails them in four ways:

1. **It is a passive vitrine.** No way to order, reserve, or signal intent; every transaction leaks to phone and WhatsApp with no shared record.
2. **It doesn't answer trust questions on the page.** Which edition is current? Is it in stock? What does this old edition supersede? These are resolved today by phone calls during the workday.
3. **It looks and loads like 2019** on the phones where the majority of the audience arrives, often on weak connections.
4. **The back-office is ceremony-heavy.** Entering a new edition into a Django 2.0 admin is slow and error-prone, so catalog freshness suffers and the owner stays dependent on his developer nephew.

### Problem Impact

- **Lost orders and friction** — buyers with real intent must leave the site to transact; some never come back.
- **Eroded trust** — silent non-delivery and invisible edition currency push customers to verify by phone or drift to competitors.
- **SEO asset at risk** — the site's Google strength sits on a dying stack; every month of delay increases migration risk and lost long-tail traffic.
- **A buried moat** — the team's manually scanned covers and summary PDFs (Morocco's only free Arabic legal content) are invisible attachments: unexploited by search, unprotected from copying.
- **Invisible revenue lines** — publishing services for professors, Gulf buyers, and forum-stand demand all exist today by phone, absent from the web presence.

### Why Existing Solutions Fall Short

- **The incumbent site** answers "what exists" but not "can I get it, is it current, is it trustworthy" — a catalog, not a sales or trust instrument, with desktop-era design for a mobile-majority audience.
- **Generic e-commerce platforms** assume accounts, payment gateways, carrier calculators, and role-based permissions — heavy machinery that fights how a 3-person Moroccan shop actually works (firmly rejected in brainstorming: KISS is constitutional).
- **Social-only selling** (where the shop already posts manually) offers no SEO, no edition trust, and no single ledger — the socials point nowhere stable.
- **No competitor treats the law-book edition as a first-class object.** Every Moroccan legal publisher's site is a flat list where the 3rd and 4th editions of the same code are indistinguishable rows. The open gap: edition currency as a feature, honest stock as a sales argument, and an authenticated, watermark-protected summary corpus.

### Proposed Solution

A three-release rewrite on a deliberately small stack — prerendered/SSR React + FastAPI + SQLite on one cheap VPS:

- **Release 1 — The Dignified Relaunch:** modern mobile-first Arabic UI (full RTL, scholarly typography, fast on 3G, SSR for SEO); book pages with the Edition Passport (edition number, print date, supersedes / superseded-by links), stock honesty (available / out of stock / out of print), and publisher attribution; author pages; WhatsApp share cards; frictionless admin (clone-to-new-edition, jacket-pair cover capture, scanner-bridge upload with automatic watermarking, autocomplete-first relations, Arabic-first RTL forms).
- **Data migration is a first-class Release 1 deliverable, not an afterthought:** the Django 2.0 database is exported (SQL dump) and remapped to the new books-as-unique-editions schema (authors M2M, categories, editions, dimensions, stock states); the media library — front cover, back cover, and scanned summary PDF for every book — migrates as the jacket-pair + summary assets of each edition, watermarked at ingest; and a 301 redirect map preserves every existing Google ranking.
- **Release 2 — Orders Without Ceremony:** client-side cart without accounts; checkout = name + phone + city + note; one dual-channel Order Ledger (web + WhatsApp + manually entered phone orders); an Order Card with three taps of truth (contacted → prepared → done/cancelled); parrot notifications (tablet sound + WhatsApp + email); tap-to-act phone links; a Gulf welcome-mat page.
- **Release 3 — Demand Creation & the Moat:** Restock Radar, new-book social flywheel (catalog entry generates the social post), stand QR posters, and an OCR-backed internal search index over the summary scans — search-inside works on the site, but raw text is never exposed; the public artifact remains the watermarked PDF (the Filigrane Fortress).

### Key Differentiators

1. **Edition trust as the moat.** Every book is a unique edition; the site treats edition currency, stock truth, and superseded-edition links as first-class features — plus an Edition Archive with legal-historical value ("the code as it stood in 2019"). No Moroccan competitor does this.
2. **WhatsApp-native, account-free orders.** Phone number as identity; checkout collapsed into one tap in the channel the shop already monitors. The site never fights WhatsApp — it swallows it into one ledger.
3. **The Filigrane Fortress.** The team's manual scanning effort is a competitive asset: every scan is watermarked at ingest, and any future OCR stays an internal search index. Full-text search visibility without giving away copyable text — quietly building the only free searchable Arabic legal-summary corpus in Morocco.
4. **A self-running catalog for three people.** Admin success is the Zero-Nephew Metric (owner independence); the catalog entry event doubles as the marketing event; trust IS the permission system (RBAC rejected as over-engineering).
5. **Modern Arabic Dignity.** Best-in-class Arabic web typography, full RTL, contemporary layout — beautiful on a cracked 2016 Android and a Paris MacBook alike, held to the impeccable design quality bar.

---

## Target Users

### Primary Users

**1. Youssef — the law student (Rabat, 23:10, phone in hand, exam tomorrow)**

Mobile-majority audience archetype: arrives on weak 3G, often late at night, from Google or a WhatsApp link shared in a class group. Wants "what is this book and can I get it" answered above the fold, wants to judge the book via the scanned summary before committing to a 90-minute bus ride to the bookstore, and wants links that unfurl beautifully when shared in chat. Today: slow 2019 pages, summary PDFs buried as attachments, no order path.

**2. Maître Benkirane — the practicing attorney (Casablanca, 15 minutes between meetings)**

Intent-driven arrival, usually a deep link from Google. Needs edition truth — "does this supersede the 2018 edition?" — without a phone call, search that understands legal structure (the code itself, its commentaries, and related doctrine, grouped by type), and ordering without ceremony. Today: edition currency is verified by phone calls during the workday; SERP snippets may show outdated editions.

**3. Haj Larbi — the provincial bookshop owner (Oujda, restocks twice a month)**

B2B reseller — a large share of Dar Al Afak's sales goes to bookshops (librairies) across the whole country, deliberately served WITHOUT reseller accounts (owner's firm KISS decision). Plans restocks around honest stock states (available / out of stock / out of print), wants one-tap "superseded by the 2024 edition →" successor links, and a "what's new since I last looked" surface that triggers a phone order. Today: silent non-delivery wrecks restocking plans.

### Secondary Users

**4. The shop team — the boss, Chafika (secretary), Mohcine (warehouse)**

Exactly three people, each wearing multiple hats (Chafika: calls + data entry + socials; Mohcine: shipping + socials). Non-technical. Every admin decision is judged by the Zero-Nephew Metric: how many times per month the owner must call his developer nephew. Want: enter a new edition in under 5 minutes (clone the previous one, shoot the jacket pair, drop in the scan), and see/act on every order the moment it lands — one Order Card list for web + WhatsApp + phone orders, three taps of truth (contacted → prepared → done/cancelled), tap-to-act phone links, parrot notifications, and catalog entry that generates the social post. Trust IS the permission system: at most two logins, no RBAC.

**5. Law professors & trainee authors**

Dar Al Afak already helps them write, design, and publish their books — an existing revenue line that is invisible today. Want their work presented with dignity and a page of their own to promote (photo, bio, all books and editions, shareable link), plus a clear Publish-With-Us path with a WhatsApp contact flow. Ego becomes the marketing engine: authors as voluntary ambassadors.

**6. The Gulf buyer (GCC states)**

Already calls about books today; the site says nothing about international ordering. Wants a visible "We ship to the GCC" welcome mat: how to order abroad via WhatsApp/email, shipping quoted per order, bank transfer.

### User Journey

**Discovery** — Google deep links (preserved by the 301 redirect map, strengthened by edition-aware snippets); WhatsApp class-group shares with clean OpenGraph cards; forum-stand QR posters; future Meta ads landing on the "what's new" shelf; author pages promoted by the authors themselves.

**First contact (no onboarding, ever)** — no accounts, no sign-up. The first five seconds on a book page answer title, cover, availability, and the order path — fast on 3G, full RTL, dignified Arabic typography.

**Core usage** — browse or sniper-search the catalog; "look inside" via the watermarked scanned summary; check the Edition Passport (edition number, print date, supersedes/superseded-by); add to a client-side cart; check out with name + phone + city + note (web form or prefilled WhatsApp message); returning customers recognized by phone number, not accounts.

**Success moment** — the order lands in the single Order Ledger; staff hear it (tablet sound), see it (WhatsApp/email), tap the customer's number, and confirm by phone/WhatsApp — the human close Moroccan business runs on. For the shop, the parallel success moment: a new edition entered in under 5 minutes, jacket shot on the office phone, scan dropped in, social post generated in one tap.

**Long-term** — resellers and attorneys return for the Restock Radar ("what's new since you last looked"); practitioners return to the Edition Archive ("the code as it stood in 2019"); authors promote their own pages; the ledger becomes the single truth of all sales across channels; search-inside (Release 3) makes the summary corpus a daily reference for the whole profession.

---

## Success Metrics

Success is measured per release, from the user's perspective first — every metric ties back to a persona and a firm scope decision.

### User Success Metrics

- **The student (Youssef):** book pages answer "what is this and can I get it" above the fold, fast on weak 3G (mobile Lighthouse ≥ 90); "look inside" opens without download ceremony; shared links unfurl cleanly in WhatsApp. Behavioral signal: catalog links circulating in class-group chats.
- **The attorney (Maître Benkirane):** edition truth without a phone call — every book page shows edition number, print date, and supersedes/superseded-by links. Proxy measure (the owner's own): how often customers still call to ask which edition is current.
- **The bookshop owner (Haj Larbi):** restock planning on truth — every title carries an honest stock state; "what's new since you last looked" visits trigger phone orders.
- **The shop team (boss, Chafika, Mohcine):** a new edition entered in under 5 minutes (timed from clone to publish); every order acknowledged the same working day (order → first contact); nephew calls → 0/month.

### Business Objectives

- **Preserve and grow the SEO moat** — Google impressions/clicks at parity or better within 3 months of relaunch, measured in Search Console against the pre-migration baseline (the 301 redirect map protects this).
- **Open the web order channel without ceremony** — rising orders/month via the web channel by end of Release 2, zero lost orders, and the Order Ledger as the single truth of ALL sales (validated by staff manually entering phone orders into it).
- **Make the catalog self-running** — the team enters and publishes without developer help; new-book social posts generated in one tap from catalog entry.
- **Surface the invisible revenue lines** — Publish-With-Us inquiries and GCC orders begin arriving through the site (leading indicator: contact taps on those pages).
- **Protect the content moat** — 100% of migrated and newly ingested scans watermarked from day one; later (Release 3), search-inside usage and long-tail organic growth without ever exposing copyable text.

### Key Performance Indicators

| Area | KPI | Target / timeframe |
|------|-----|--------------------|
| Performance | Mobile Lighthouse score | ≥ 90 at launch (R1) |
| SEO | Impressions & clicks vs pre-migration baseline | Parity or better within 3 months |
| Admin efficiency | Time to enter a new edition | < 5 minutes |
| Owner independence | Developer-nephew calls | 0 per month |
| Asset protection | Scans watermarked (migrated + new) | 100% from day one |
| Orders (R2) | Orders/month via web channel | Rising trend from launch |
| Orders (R2) | Order → first contact | Same working day |
| Orders (R2) | Lost orders | Zero |
| Ledger adoption (R2) | Phone orders manually entered by staff | Regular use = ledger is the single truth |
| Moat (R3) | Search-inside usage; long-tail impressions | Growth after 50-book pilot |
| Social (R3) | New-book posts from the flywheel | ≥ 1 per new book, near-zero manual effort |
| Physical (R3) | Stand QR scans | Tracked per event |

---

## MVP Scope

### Core Features

The MVP is **Release 1 — "The Dignified Relaunch"** (the session's cut line: ship the catalog first; orders are a fast follow-up).

1. **Modern mobile-first Arabic UI** — full RTL, scholarly Arabic typography, fast on weak 3G, SSR/prerendered for SEO (prerendered React + FastAPI + SQLite on one cheap droplet).
2. **Book pages with the Edition Passport** — edition number, print date, supersedes / superseded-by links; honest stock states (available / out of stock / out of print); publisher attribution ("Édité par Dar Al Afak" vs "Distribué pour [X]").
3. **"Look inside"** — the scanned summary PDF promoted from buried attachment to first-class feature, watermarked at ingest.
4. **Author pages** — photo, bio, all books and editions, shareable link.
5. **WhatsApp share cards** — clean OpenGraph meta (cover + title + author in Arabic) so links unfurl beautifully in chat.
6. **Legal-structure search** — results grouped by type (the code, its commentaries, related doctrine); SQLite FTS5 exact-match acceptable for v1.
7. **Frictionless admin** — clone-to-new-edition, jacket-pair cover capture, Scanner Bridge ingest with server-side cleanup and watermarking, autocomplete-first authors/categories, Arabic-first RTL forms.
8. **Full data migration** — SQL dump from Django 2.0 remapped to the new books-as-unique-editions schema (authors M2M, categories, editions, dimensions, stock states); media (front cover + back cover + summary.pdf per book) migrated as watermarked jacket/summary assets.
9. **SEO preservation** — a 301 redirect map for every old book URL.

### Out of Scope for MVP

**Firm rejections (never, not merely deferred):**

- Online payment — orders complete by phone/WhatsApp after staff contact.
- Reseller accounts, negotiated discounts, wholesale price mirrors — KISS; resellers peek and order like everyone else.
- Customer accounts — phone number is the identity.
- RBAC / roles-and-permissions machinery — trust IS the permission system (three people, at most two logins).
- Carrier picker / shipping calculator — shipping is a per-order human judgment call.
- AI-rewritten legal text — trust risk; only OCR of authentic publisher scans, and only later, as an internal index.

**Deferred to Release 2 (Orders Without Ceremony):** cart, checkout (name + phone + city + note), WhatsApp-send option, dual-channel Order Ledger, Order Card states, parrot notifications, printable packing slip, Gulf welcome-mat page.

**Deferred to Release 3 (Demand Creation & the Moat):** Restock Radar, new-book social flywheel, stand QR posters, OCR-backed search-inside, Publish-With-Us expansion, Meta ads landing alignment.

### MVP Success Criteria

- Mobile Lighthouse ≥ 90 at launch.
- SEO parity or better within 3 months (Search Console impressions/clicks vs the pre-migration baseline).
- Time-to-enter a new edition < 5 minutes; nephew calls → 0/month.
- 100% of migrated and new scans watermarked.

**Decision gate to Release 2:** catalog relaunched with Google rankings intact and the team entering books confidently. Revisit deferred items only after Release 2 metrics prove the team trusts the order pipeline.

### Future Vision

- **Release 2 — Orders Without Ceremony:** the cart lands; orders flow into one dual-channel ledger (web + WhatsApp + manually entered phone orders); three taps of truth per order (contacted → prepared → done/cancelled); parrot notifications (tablet sound + WhatsApp + email); tap-to-act phone links; a printable packing slip; the Gulf welcome mat opens international ordering.
- **Release 3 — Demand Creation & the Moat:** the site starts creating demand (Restock Radar, new-book social flywheel, stand QR posters) and quietly builds the only free searchable Arabic legal-summary corpus in Morocco — search-inside works on the site, raw text is never exposed, and the watermarked PDF remains the only public artifact (the Filigrane Fortress).
- **In 2–3 years:** the trusted home of Moroccan legal publishing — authors as voluntary ambassadors, one ledger as the single truth of all sales across web/WhatsApp/phone, and a three-person shop running the whole thing without a developer on call.
