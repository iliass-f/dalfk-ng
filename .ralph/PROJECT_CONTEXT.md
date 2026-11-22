# dalfk-ng — Project Context

## Project Goals

dalfk-ng rewrites Dar Al Afak's 2019-era static catalog — the digital storefront of Morocco's leading Arabic law-book publisher, which edits and distributes ~90% of the country's Arabic legal titles — into a mobile-first, RTL-first catalog and order-request platform: visitors can evaluate a book above the fold, trust its edition currency, look inside a watermarked scan, and request an order without payment or accounts, while the three-person shop — plus family hands on the accounts — runs every sale from one dual-channel Order Ledger closed by phone and WhatsApp. Differentiators: edition trust as a first-class object (Edition Passport + Edition Archive), WhatsApp-native account-free ordering, the watermark-protected Filigrane Fortress summary corpus, and a Zero-Nephew admin the owner runs without developer help. Target users: law students and practicing attorneys on phones, provincial bookshops that restock without accounts, law professors as ambassador-authors, and GCC buyers. Three releases: (1) The Dignified Relaunch — catalog, frictionless admin, full data/media migration with 301-redirect SEO preservation; (2) Orders Without Ceremony — the WhatsApp-native order pipeline; (3) Demand Creation & the Moat — restock radar, social flywheel, and search-inside that never exposes raw text.

## Scope Boundaries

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

## Non-Functional Requirements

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

## Design Guidelines

Foundation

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
