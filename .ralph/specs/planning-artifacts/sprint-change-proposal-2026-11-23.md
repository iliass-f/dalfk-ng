# Sprint Change Proposal — dalfk-ng — 2026-11-23

**Workflow**: bmad-bmm-correct-course (fresh session) · **Trigger**: Migration dress-rehearsal
findings on real data · **Mode**: Batch · **Status**: APPROVED (owner, 2026-11-23)

---

## Section 1 — Issue Summary

During the Epic 3 dress rehearsal on the real legacy catalog (2,100 books imported,
NFR-8 audit 5,430/5,430), two bugs and one **architecture conflict** surfaced:

1. **CSP blocks hydration site-wide (architecture conflict).** RR7 prerendering ships
   hydration data as *inline* `<script>`s. Caddy's CSP (architecture decision,
   `script-src 'self'`) blocks them → React never hydrates on **any** page: search renders
   empty, no mobile menu, no JacketPairViewer, no future cart. Evidence: Playwright probe
   2026-11-23, 8 × `Executing inline script violates CSP directive 'script-src 'self''`.
   CI stayed structurally green because e2e gates run without Caddy (no CSP header) and the
   no-JS gate tests content-in-HTML by design.
2. **Two plain bugs** (already fixed, recorded in §D of the ledger, commits `aeec64d`,
   `668cc82`) — safe lane, no pipeline.
3. **Owner product decisions** pending before the 301 map freezes at cutover: slug
   strategy (⑦) and legacy `/media/*` image URLs (⑧).
4. **Data gap found on inspection**: legacy `authors_author` carries `photo` +
   `description`, but the importer maps only `name` → author pages (Story 1.8 surfaces)
   render without photos/bios. Verified scope: **70/989 photos (all 70 files present in
   `legacy_backup/media/`), 493/989 non-empty bios**.

**Category**: Technical limitation discovered during implementation (CSP), plus
stakeholder decisions (⑦⑧) — not a misunderstanding of original requirements.

**Preserved lesson (Ledger E)**: validate generated artifacts (maps, CSP, URLs) against
the LIVE legacy site / real stack, never against the generator's own output. Three
strikes of the same class: Docker pair, 301 pattern, CSP.

---

## Section 2 — Impact Analysis

### Epic impact

| Epic | Impact |
|---|---|
| Epic 1 (done) | **Reopens.** 5 new stories appended (1.12–1.16): CSP repair, compose-smoke e2e, author photos/bios, infinite scroll, autocomplete |
| Epic 2 (done) | None |
| Epic 3 (done) | None — decisions ⑦⑧ recorded as notes, no story rework |
| Epic 4 (next) | 4.1 inherits the *amended* CSP policy; **4.6 (launch/flip) gains a hard gate**: CSP hydration verified before DNS flip |
| Epic 5 / 6 | No rework. Existing fences (R1→R2 gate, CNDP before 5.5) unchanged |

### Artifact conflicts

| Artifact | Change |
|---|---|
| Architecture (Transport & security headers row) | CSP `script-src` directive amended + justification (Detailed Proposal A) |
| epics.md | 5 new stories (1.12–1.16), Story 4.6 gate + decision notes (Proposals B–G) |
| sprint-status.yaml | Reopen epic-1, add 5 stories, **reconcile stale statuses** (file still shows epics 2/3 `backlog` while reality is 22/44 done), add story_context entries |
| `.ralph/@fix_plan.md` | Regenerated via `bmalph implement --force` (progress preserved) — new stories enter file order before Epic 4 |
| PRD | No change (no FR/MVP impact) |
| UX spec | Infinite scroll + autocomplete extend 1.5/1.9 surfaces; existing RTL/WCAG patterns reused — no new spec pages |

### Technical impact

- Dev compose + production Caddyfile: one directive change + updated CI header assertion.
- Importer: new author photo/bio mapping + a no-watermark media-kind branch (audit rows
  preserved). `server/migration` only — no schema change beyond `photo_path`/`bio` use.
- CI: one new compose-smoke job (Docker already available in the workflow).

---

## Section 3 — Recommended Approach

**Path: Direct Adjustment (Option 1)** — no rollback, no MVP reduction. Epics 1–3 work
stands; 5 stories are added and one gate is tightened.

**Effort**: Medium (≈5 stories at the observed 8–15 min/story Ralph pace ≈ 1–1.5 h).
**Risk**: Low — each new story is independently verifiable; the CSP repair is verified by
the existing headless probe pattern before anything else proceeds.

**Timeline impact**: Ralph's next run processes stories 1.12–1.16 *before* Epic 4, so the
flip (4.6) happens after all course-corrected work lands. This is deliberate: nothing
regresses at cutover, and the fence ("CSP before Epic 5 and before the flip") is
satisfied structurally by file order rather than by convention.

---

## Section 4 — Detailed Change Proposals

### A. Architecture amendment — CSP vs hydration (Ledger ①)

**Decision (this session's call, replacing the ledger's "builder-generated global hash
list" recommendation):** adopt the **documented `unsafe-inline` fallback for `script-src`
only**.

**Why the primary recommendation changed.** The ledger's primary option (builder computes
inline-script hashes → Caddy imports a snippet) does not survive its own known wrinkle:
hydration data differs **per page**, so hashes differ per page, so a single global list
cannot cover it. The per-page rescue (meta CSP injected by the builder) collides with the
CSP **two-policy intersection rule**: a browser applies header *and* meta policies
together, so a header `script-src 'self'` (no hashes) blocks all inline scripts even when
the meta policy carries the right hashes — the header directive would have to be removed
for HTML responses and re-asserted per matcher for `/api`/`/admin`. That is build-time +
proxy machinery of exactly the class that struck three times this week (self-consistent
artifacts that pass their own generator's checks). Nonce support in RR7 remains unclear.

**Compensating controls that keep the threat posture honest** (the threat was third-party
script injection and user-supplied markup):

- nh3 allow-list sanitizer on descriptions (mandated, tested by
  `test_description_sanitizer_xss_fixtures`) — no user-supplied inline script/handler path
- no third-party JS anywhere (DR-3); `default-src`, `style-src`, `img-src`, `frame-src`,
  `frame-ancestors 'none'` (admin) all stay **unchanged and strict**
- the new compose-smoke gate (Story 1.13) makes any future header regression *visible*
- revisit strict script-CSP post-cutover as an optional backlog hardening item — not
  sequenced.

**Architecture OLD** (Transport & security headers row, verified verbatim 2026-11-22):

> CSP `default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'`
> (Radix/React Aria inline positioning); `img-src 'self'; frame-src 'self'` (same-origin
> pdf.js iframe); `frame-ancestors 'none'` on admin

**Architecture NEW**:

> CSP `default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self'
> 'unsafe-inline'`; `img-src 'self'; frame-src 'self'` (same-origin pdf.js iframe);
> `frame-ancestors 'none'` on admin — **amended 2026-11-23**: `script-src` carries
> `'unsafe-inline'` because RR7 prerendering ships per-page hydration data as inline
> scripts (a global hash list cannot cover per-page data; per-page meta CSP fails the
> two-policy intersection rule against the header policy; nonce support in RR7 unclear).
> Compensating controls: nh3 sanitizer allow-list, no third-party JS, remaining
> directives strict, compose-smoke hydration gate (Story 1.13). Same-origin pdf.js
> iframe and frame-ancestors 'none' unchanged

The trailing "header set asserted by CI test" clause stands — **the test asserts the
amended set** (Story 1.12 updates the assertion; deleting the test is forbidden).

### B. New Story 1.12 — CSP & Hydration Repair (implements A; HARD GATE)

> As a **visitor on any device**, I want **the site interactive — menus, jacket
> flip, search** — so that **the site behaves like a site, not a brochure**.

**Acceptance Criteria:**

- **Given** the amended architecture decision (A above), **When** the Caddy CSP is
  emitted in `deploy/compose.dev.yaml` and the production config templates, **Then**
  `script-src` carries `'unsafe-inline'` beside `'self'`, with a dated justification
  comment; every other directive is byte-identical to today's
- **Given** the Story-1.1 CI security-header test, **When** it runs, **Then** it asserts
  the *amended* policy set (the assertion is updated, never deleted)
- **Given** the dev stack with real Caddy, **When** the headless probe (Playwright,
  existing local pattern) loads `/search/?q=القانون`, **Then** book-result links render
  (> 0), the console records **zero** CSP violations, the mobile menu toggles, and the
  JacketPairViewer opens showing the back cover
- **Given** any prerendered public page, **When** hydration completes, **Then**
  interactivity works (overlay open, search focus, menu)
- **Given** the admin SPA served through Caddy under the amended policy, **When** the
  owner signs in and navigates, **Then** no new console errors appear

**Gate**: lands before any interactive public story (1.15/1.16), before Epic 5, and
**before the flip (4.6)**. Verified by re-running the probe — evidence attached to the
story.

### C. New Story 1.13 — Compose-Smoke E2E Through Real Caddy (closes the CI-blindness class)

> As a **the team**, I want **CI to test through the real Caddy stack** — so that
> proxy-config bugs (the Docker pair, the 301 pattern, CSP — three strikes) can never
> hide behind green again.

**Acceptance Criteria:**

- **Given** `deploy/scripts/compose-smoke.sh`, **When** run, **Then** it boots the real
  Compose stack (Caddy + app + builder) against a seeded data volume and executes the
  Playwright hydration probe of Story 1.12 (search links > 0, zero CSP errors, jacket
  viewer, mobile menu), exiting non-zero with the console log attached on failure
- **Given** CI, **When** the workflow runs, **Then** a blocking job executes
  compose-smoke against built images — a Caddy regression fails the build
- **Given** the script header, **When** read, **Then** it names the three strike-class
  bugs it exists to catch (Ledger E lesson made mechanical)
- **Given** the runtime budget, **When** measured, **Then** the smoke completes in
  ≤ 5 minutes

### D. New Story 1.14 — Author Photos & Bios (Ledger ④, rescope: 70 photos / 493 bios)

> As a **visitor and a sharing author**, I want **author pages carrying the photos and
> bios the legacy site already had** — so that inheritance is complete, not partial.

**Acceptance Criteria:**

- **Given** the importer, **When** it runs against the dump, **Then** `photo` and
  `description` map to the author's `photo_path` and `bio`; the 70 referenced photo
  files are verified to exist before ingest — a missing file is reported, never silent
- **Given** author portraits are not covers, **When** they enter the media pipeline,
  **Then** they flow through the ONE pipeline's validation + resize stages as a distinct
  media kind **without the seal watermark**, with audit rows written (DR-1 invariant
  preserved; only the watermark stage is skipped by kind)
- **Given** the run report, **When** reconciliation prints, **Then** 70/70 photos and
  493/493 non-empty bios reconcile 1:1; empty legacy values stay empty in the data
- **Given** legacy bios may carry legacy markup, **When** stored, **Then** they are
  nh3-sanitized against the description allow-list
- **Given** an author page, **When** rendered, **Then** the photo shows at fixed aspect
  (lazy-loaded) and the bio in the description typography; the 919 photo-less authors
  keep the existing placeholder behavior
- **Given** the NFR-8 audit, **When** it runs over the migrated set + 70 new assets,
  **Then** 0 missing / 0 unwatermarked-cover exceptions

### E. New Story 1.15 — Infinite Scroll (Ledger ⑤, after CSP)

**Acceptance Criteria:**

- **Given** a catalog/category/author listing, **When** the sentinel enters the
  viewport, **Then** the next page is fetched from the existing pagination data and
  appended as BookCards with an honest loading indicator, and the URL updates via
  `pushState`
- **Given** JavaScript disabled, **When** any listing is crawled, **Then** pagination
  links remain complete in the initial HTML (NFR-16 unaffected — this is enhancement,
  not replacement)
- **Given** appended results, **When** a screen reader listens, **Then** an `aria-live`
  region announces the addition politely; focus order and scroll restoration on Back
  remain correct
- **Given** the performance gates, **When** compose-smoke + Lighthouse run, **Then**
  LCP/p95 budgets still pass

### F. New Story 1.16 — Search Autocomplete (Ledger ⑥, after CSP)

**Acceptance Criteria:**

- **Given** `GET /api/suggest?q=…`, **When** queried, **Then** it returns top 5 books +
  3 authors with the same Arabic normalization as search; p95 ≤ 100 ms measured
- **Given** typing in the search box, **When** requests fire, **Then** they are debounced
  (~250 ms) and superseded requests are aborted via `AbortController` — no zombie UI
  updates
- **Given** the suggestion popup, **When** used, **Then** it implements the RTL WCAG
  combobox pattern (`aria-expanded`, `aria-activedescendant`, arrow keys, Escape closes,
  focus returns to the input)
- **Given** Enter or a tapped suggestion, **When** activated, **Then** navigation goes to
  `/search/?q=…` (book suggestion → book page); with JS disabled, Enter still submits the
  search form
- **Given** the anti-abuse table, **When** tuned, **Then** `/api/suggest` gets its own
  300/min/IP limit (60/min/IP is too tight for typing); `/api/search` keeps 60/min/IP

### G. Story 4.6 amendment — flip gate + ⑧ watch

**Story 4.6, first AC, OLD:**

> **Given** Epics 1–3 complete and the ops plane green (4.1–4.5)

**NEW:**

> **Given** Epics 1–3 complete, the ops plane green (4.1–4.5), and the CSP-hydration
> verification green (Story 1.12 probe re-run + Story 1.13 compose-smoke through the
> production-shaped stack)

**Story 4.6, appended AC (decision ⑧ recorded as a verification, not new scope):**

> **Given** Search Console image-query data for the 4–6 weeks after cutover
> **When** the owner reviews legacy `/media/*` traffic
> **Then** the accept-the-loss decision (2026-11-23) is revisited only if the image-query
> collapse is material — legacy media remains in `legacy_backup/` so a media URL map can
> still be built later without re-import

### H. Decisions recorded (owner, 2026-11-23) — appended to epics.md as a decision block

1. **⑦ Slug strategy**: imported books keep canonical `/books/legacy-{id}` at launch; the
   rehearsed 301 map stands unchanged. Readable Arabic slugs are deferred post-cutover
   pending Search Console data; new books may use readable slugs from the publish flow.
2. **⑧ Legacy `/media/*` URLs**: accepted loss at cutover; revisited only on material
   Search Console image-query evidence (see G).

---

## Section 5 — Implementation Handoff

**Scope classification: Moderate** (backlog reorganization + one architecture amendment;
no fundamental replan).

| Recipient | Responsibility |
|---|---|
| This session (SM lane) | Apply epics.md edits (B–H), sprint-status.yaml reconciliation, architecture amendment; then owner runs `bmalph implement --force` to regenerate `.ralph/@fix_plan.md` with progress preserved |
| Ralph (dev loop) | Stories 1.12 → 1.16 → 4.1–4.6 → 5.x in regenerated file order |
| Owner | DO droplet + SSH + DNS access checklist; SMTP decision at cutover; CNDP declaration before Story 5.5 |

**Success criteria**: headless probe green (zero CSP errors) after 1.12; compose-smoke
blocking in CI after 1.13; author pages show photos/bios after 1.14; flip gate (G) green
on launch night.

**Stop points (unchanged, re-armed)**: SMTP decision at cutover · CNDP prior declaration
before Story 5.5 · R1→R2 flip review at ~#27–28.
