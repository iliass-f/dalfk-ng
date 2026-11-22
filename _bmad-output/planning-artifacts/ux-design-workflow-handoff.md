# UX Design Workflow Handoff — dalfk-ng

**Purpose:** persistent state for resuming the `bmad-create-ux` workflow (Create mode) in a
new session with a more capable model. Read this file before continuing.

> **STATUS 2026-11-22: WORKFLOW COMPLETE.** All 14 steps finished and saved. The spec is
> `_bmad-output/planning-artifacts/ux-design-specification-dalfk-ng-2026-11-22.md`
> (`stepsCompleted: [1..14]`, `lastStep: 14`, `status: complete`).
> Workflow status: `_bmad-output/workflow-status.md`.
> **Next action is no longer in this workflow** — it is the presentation mockup set for the
> owner's uncle (main pages, mobile + desktop), which was deliberately deferred until after
> step 13 so nothing gets redrawn. After that: Solution Architecture (ARCH), then Epics.

**Config:** `_bmad/config.yaml` → project_name: dalfk-ng · user_name: BMad · language: English ·
planning_artifacts: `_bmad-output/planning-artifacts`

---

## 1. Where the workflow stands

Workflow: `_bmad/bmm/workflows/2-plan-workflows/bmad-create-ux-design/workflow.md`
Output file: `_bmad-output/planning-artifacts/ux-design-specification-dalfk-ng-2026-11-22.md`

| Step | Status |
|------|--------|
| 1 — Init | ✅ complete |
| 2 — Project Understanding (Executive Summary) | ✅ complete, saved |
| 3 — Core User Experience | ✅ complete, saved |
| 4 — Desired Emotional Response | ✅ complete, saved |
| 5 — UX Pattern Analysis & Inspiration | ✅ complete, saved |
| 6 — Design System Choice | ✅ complete, saved — **themeable hybrid** (Tailwind + React Aria/Radix + Dar Al Afak tokens) |
| 7 — Defining Core Experience | ✅ complete, saved — **the five-second answer** is the defining experience |
| 8 — Visual Foundation | ✅ complete, saved — palette **sampled from the seal** (#BE1348), Noto Naskh + Noto Sans Arabic, 4px base |
| 9 — Design Directions | ✅ complete, saved — **Direction 1 "السجل الرسمي" locked**; showcase at `ux-design-directions.html` |
| 10 — User Journey Flows | ✅ complete, saved — five journeys with Mermaid diagrams (J-1, J-2, J-3, J-5, J-4) |
| 11 — Component Strategy | ✅ complete, saved — semantics-based primitive/custom split; 20 custom components; 5-phase roadmap |
| 12 — UX Patterns | ✅ complete, saved — 7 pattern categories + 5 custom pattern rules |
| 13 — Responsive & Accessibility | ✅ complete, saved — 6 breakpoints, WCAG 2.1 AA, forced-colors, 8-item review checklist |
| 14 — Complete | ✅ complete, saved — traceability map added; `workflow-status.md` created |

**All 14 steps complete.** Frontmatter: `stepsCompleted: [1..14]`, `lastStep: 14`, `status: complete`.

**Validation performed:** 33/33 required sections present · 5 Mermaid diagrams well-formed ·
32/32 PRD FRs traced in the §PRD Traceability map · 13/18 NFRs traced (the 5 omitted are
backend/ops with no UX surface, listed explicitly) · 3/3 DRs traced · frontmatter well-formed ·
spec is 137 KB / 1826 lines.

**Owner sequencing decision (2026-11-22):** finish steps 10–13 fully (journeys → components →
patterns → responsive/a11y) **before** building the presentation mockup set for the owner's uncle.
So: do NOT build final mockups mid-workflow. The only mockups that exist now are the six
design-direction explorations (step 9), which serve the direction choice, not presentation.

**Step 10 decisions (binding on steps 11–13):**
- Cart = **bottom sheet drawer** (~85% height; header + items + running total + «إتمام الطلب»);
  closes on swipe-down or Escape.
- Checkout = **one-screen form** (name, phone, city, note) with cart summary + computed total
  above; submits to the Order Ledger. WhatsApp is a *prefilled* path, not the primary submit.
- Staff order entry = **inline quick-add row inside the Order Ledger** (title, qty, price, phone,
  city, note, large «أضف» button) — staff never leave the Ledger.
- Desktop book page (≥1024px) = **two columns**, start (right) side = cover + facts, other side =
  description + related; thumb bar becomes a **sticky action rail**. Same DOM, layout only.
- Admin = **Arabic RTL throughout** (not English LTR like the Django admin).
- Print stylesheet = **packing slip + Edition Passport**.
- Summary reader = **in-page full-screen reader**, opens at page 1 in R1; page-anchored deep links
  arrive with search-inside (J-8, R3).
- Order Ledger = **one list with state filters** (جديد / تم التواصل / تم التجهيز / تم / ملغى),
  newest first, stale orders (>4 working hours uncontacted) flagged at the top.
- Out-of-print books = **stay visible in the catalog with a «نفدت» chip and a one-tap successor
  link** — never removed, never hidden from search.

**Step 11 decisions (binding on steps 12–13):**
- The primitive/custom split rule is **semantics-based**: *if the semantics are ours, build it; if
  the semantics are universal, borrow it.*
- The three key overlays (ThumbBar, CartSheet, JacketPairViewer) are **custom structure, primitive
  behaviour** — Radix Dialog underneath for focus trap/Escape/scroll lock, our anatomy and CTA
  hierarchy on top.
- The summary reader is **pdf.js inside an iframe**, serving the already-watermarked PDF (the
  browser never receives an unwatermarked file). R1 opens at page 1; page-anchored deep links
  arrive with search-inside (J-8, R3).
- Radix and React Aria are used **headless, always** — no library CSS, no themed provider.
- **No physical-direction utilities** (`ml-`, `pr-`, `left-`) anywhere — logical properties only;
  a physical-direction utility is a review-blocking bug.
- 20 custom components specified: EditionPassport, StockChip, RecordBlock, ThumbBar, CartSheet,
  JacketPairViewer, SummaryReader, DescriptionPanel, AttributionLine, OrderCard,
  OrderQuickAddRow, BookCard, Seal, PriceTag, Breadcrumb, StateStamp, WhatsNewShelf,
  SearchResultGroup, PublishWithUs, + the one-screen checkout form.
- Roadmap order: **Phase 1 = the FR-2 contract** (RecordBlock, StockChip, AttributionLine,
  PriceTag, Seal, EditionPassport, BookCard, ThumbBar) → Phase 2 = visitor depth → Phase 3 = the
  order → Phase 4 = the shop → Phase 5 = long tail. Phase 1 alone delivers the core promise.

## 1b. Decisions taken in steps 6–7 (resume here — do not re-litigate)

**Step 6 — design system:** Themeable hybrid. Tailwind CSS (purged) + headless accessible
primitives (React Aria for form controls, Radix for overlays) + a custom Dar Al Afak token and
component layer (Edition Passport, StockChip, OrderCard, BookCard, AttributionLine,
WhatsNewShelf, Seal). Rationale: uniqueness is constitutional but WCAG 2.1 AA (NFR-14) must not be
hand-rolled; Tailwind's purge is the lever for NFR-2/3. Cost consciously accepted: we author the
token layer and custom components ourselves.

**Step 7 — defining experience:** The **five-second answer** (the deep-linked book page) is THE
defining experience; the Order Card is its staff-side mirror. Visitor mental model = **shoppers
first** (legal reader second). Pattern stance = **familiar frame + novel trust layer** (no novel
page frame, or the five seconds are lost). Mechanics = **four-tier hierarchy at 360×640**:
1 Identity (jacket-pair cover, title, authors) → 2 Currency (edition no., print date, seal mark) →
3 Facts (stock chip, price, attribution) → 4 Action (fixed thumb bar: order + look-inside + phone).

**Owner corrections folded into step 7 (must be honored downstream):**
- **Front + back covers** are shown as a composed jacket-pair image above the fold (legacy
  behavior) and open in a **tappable full-screen jacket-pair viewer** (front/back/extra shots,
  pinch-zoom, swipe, counter, closes back to exact scroll+focus). Catalog `BookCard` shows the
  front cover only, to save bytes.
- **The summary (FR-4)** is a **secondary action in the thumb bar** ("انظر داخله"), opening the
  watermarked PDF in an **in-page full-screen reader** — never a download link, never "تحميل الملف".
  A quieter second link sits at the end of the description.
- **The WYSIWYG description** (Django admin rich-text field) sits **below the fold in the page's own
  flow**, in a bordered but properly typeset RTL panel. Never collapsed, never truncated. Must be
  **sanitized server-side on render** with an allow-list (`p`, `ul`, `ol`, `li`, `strong`, `em`,
  `br`, `a[href]`; strip `script`/`style`/handlers/`iframe`/`object`/inline `style`), scoped to a
  `.book-description` container. Its **plain-text excerpt is derived server-side** for OG/meta
  descriptions. This is a sanitization surface, not cosmetic — relevant to NFR-10/NFR-14.

## 2. The pending Step 6 decision — RESOLVED (see §1b above)

Three design-system approaches were presented. Analysis summary for re-presentation:

1. **Fully custom** — max uniqueness + smallest payload; highest cost; a11y risk on us (NFR-14).
2. **Established system (Material/Ant)** — fastest, but generic look, heavy runtime JS, LTR-first
   — conflicts with Arabic dignity + ≤ 1 MB budget.
3. **Themeable hybrid (RECOMMENDED): Tailwind CSS + headless accessible primitives (React Aria /
   Radix) + custom Dar Al Afak tokens/components** — custom visual identity on proven a11y/RTL
   primitives; purged tiny CSS; SSR-friendly; signature objects (Edition Passport, stock chips,
   Order Card) become custom components. Moderate learning curve.

Decision factors: uniqueness is constitutional ("dignity is the look" is in the brief),
performance is constitutional (NFR-1/2/3), small team, WCAG 2.1 AA, simple maintenance.

The new session should re-present this choice to the user (collaborative decision, not
recommendation-only), then run the step's A/P/C menu, save the chosen option per the step's
content structure, and continue to step-07. **→ DONE 2026-11-22: hybrid chosen, saved.**

## 3. Owner-provided context (beyond the PRD) — already folded into the saved document

- **Legacy site is NOT static/web-1.0:** it is a dynamic Django 2.0 + jQuery site with a Django
  admin. "Static" in the PRD/brief means *passive vitrine* (no ordering, no trust answers). The
  owner corrected this during step 2. Django-admin ceremony (~9 models, ~5 user accounts) is the
  pain the Zero-Nephew admin replaces.
- **Legacy screenshots:** `old-website-screenshots/` (8 files: homepage top/bottom, book page
  top/bottom, about ×2, authors, catalogues, books listing, django-admin). Key findings, already
  reflected in the saved doc: existing maroon brand + pink breadcrumbs + phone-in-header; proto
  what's-new shelf (إصدارات جديدة); "الطبع الأخير" pill; buried "تحميل الملف" summary link;
  author cards with anonymous silhouettes + Latin names + duplicates; French titles truncating
  mid-word; 9-field hero search form; no stock states, no edition relationships, no order path.
- **Brand direction:** `logo_daralafak.png` at project root — oval seal, deep maroon-burgundy
  (≈ #A02B4C) on white with light-gray frame, Arabic calligraphic voice. Direction: evolve the
  legacy palette (not a rebrand); seal/stamp motif becomes the Edition Passport's visual language.
- **Owner correction on cart:** users must be able to add multiple items to the order before
  checking out with contact info (FR-17/FR-18 multi-item cart). Already folded into the saved
  Core User Experience section.
- **Validation note (PRD validation 4.5/5):** treat as fixed contracts — (a) the book-page layout
  contract (PRD L163 + L129 → FR-2 acceptance + §7's 360×640 viewport): nine elements above the
  fold; (b) the what's-new shelf (FR-32) is a specified surface "mockable from one read" —
  mockups must match it, not redesign it.

## 4. Working agreements observed in this collaboration

- Use the `question` tool for every interactive step (A/P/C menus, confirmations).
- Show analysis before generating; save only on "C"; update `stepsCompleted` after saving.
- The owner actively corrects and adds inputs (screenshots, logo, domain facts) mid-step —
  invite and fold in their corrections before saving.
- Output language: English. Document naming convention: dated files in planning-artifacts.

## 5. Suggested resume prompt for the new session

> Use the bmad-create-ux skill. Continue the existing UX design workflow for this project in
> Create mode — do not start over. The specification is
> _bmad-output/planning-artifacts/ux-design-specification-dalfk-ng-2026-11-22.md with
> stepsCompleted [1–5]; step 6 (Design System Choice) is in flight. Read
> _bmad-output/planning-artifacts/ux-design-workflow-handoff.md first, then resume at step 6,
> re-present the design-system decision to me, and continue from there. Owner inputs: legacy
> site screenshots in old-website-screenshots/, brand seal at logo_daralafak.png. Honor the
> PRD-validation contracts (book-page layout contract; FR-32 shelf as specified).
