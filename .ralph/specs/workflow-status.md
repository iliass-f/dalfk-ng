# Workflow Status — dalfk-ng

**Project:** dalfk-ng
**Config:** `_bmad/config.yaml` → planning_artifacts: `_bmad-output/planning-artifacts`
**Language:** English

---

## Completed Workflows

### create-ux-design (CU) — Create UX Design

- **Status:** ✅ complete
- **Mode:** create
- **Completed:** 2026-11-22
- **Steps completed:** 1–14 (all)
- **Agent:** ux-designer (Sally)
- **Output:** `_bmad-output/planning-artifacts/ux-design-specification-dalfk-ng-2026-11-22.md`
- **Supporting assets:**
  - `_bmad-output/planning-artifacts/ux-design-directions.html` — 6 design-direction explorations (book page at 360×640), Direction 1 locked
  - `_bmad-output/planning-artifacts/ux-design-directions/direction-{1..6}.html` — standalone full-screen review pages
  - `_bmad-output/planning-artifacts/ux-design-workflow-handoff.md` — collaboration record and binding decisions

**Key decisions recorded:**

| Area | Decision |
|---|---|
| Design system | Themeable hybrid — Tailwind CSS + headless primitives (React Aria / Radix) + custom Dar Al Afak tokens & components |
| Defining experience | The five-second answer (the deep-linked book page); the Order Card is its staff-side mirror |
| Visual direction | Direction 1 — «السجل الرسمي» (The Official Record) |
| Brand maroon | `#BE1348`, sampled pixel-by-pixel from `logo_daralafak.png` (supersedes the ≈ #A02B4C approximation) |
| Typography | Noto Naskh Arabic (reading) + Noto Sans Arabic (UI) + Source Serif 4 / Source Sans 3 (Latin) |
| Spacing | 4px base, compact boxes with generous Arabic leading |
| Primitive/custom split | Semantics-based: *if the semantics are ours, build it; if universal, borrow it* |
| Cart | Bottom sheet drawer |
| Checkout | One-screen form (name, phone, city, note) → Order Ledger |
| Staff order entry | Inline quick-add row inside the Order Ledger |
| Desktop book page | Two columns + sticky action rail (≥1024px) |
| Admin | Arabic RTL throughout |
| Print | Packing slip + Edition Passport |
| Summary reader | pdf.js in an iframe, serving the already-watermarked PDF |
| Order Ledger | One list with state filters; stale orders flagged first |
| Out-of-print | Stays visible with a «نفدت» chip and a one-tap successor link |
| Accessibility | WCAG 2.1 AA (NFR-14), forced-colors supported, Arabic screen-reader pass required |

**Contract honored:** the book-page layout contract (FR-2 — nine elements above the fold at 360×640) and the FR-32 what's-new shelf as specified. All six design-direction mockups were **measured programmatically**, not judged by eye: zero overflow at 360×640 with all nine FR-2 elements above the fold in every direction.

---

### create-architecture (ARCH) — Solution Architecture

- **Status:** ✅ complete
- **Mode:** create
- **Completed:** 2026-11-22
- **Steps completed:** 1–8 (all)
- **Agent:** architect (Winston)
- **Output:** `_bmad-output/planning-artifacts/architecture-dalfk-ng-2026-11-22.md`
- **Inputs:** PRD (approved) · product brief · UX spec + handoff · owner assets

**Key decisions recorded:**

| Area | Decision |
|---|---|
| Frontend | React Router v7 framework mode (prerender, ssr:false) public site + Vite SPA admin; create-react-router + create-vite starters |
| Backend | FastAPI 0.165 + SQLAlchemy 2.1 + SQLite (WAL, one writer); uv-managed Python 3.13 |
| Prerendering (open item #1) | Event-triggered full rebuild on-droplet via a Node builder container; loaders fetch the FastAPI internal API; stale-until-regenerated ~1–3 min |
| Media ingest (open item #3) | One pipeline (Scanner Bridge + migration): validate → Pillow watermark/resize → pikepdf stamp → Ghostscript downsample; in-process worker + jobs table |
| Cart (open item #2) | Zustand persist → localStorage, hydrates after first paint |
| Accounts (owner-corrected) | Named staff accounts, TOTP-only (no passwords); boss + uncle hold `can_manage_users`; actor attribution on every mutation — **PRD delta on FR-13 flagged** |
| Parrot / notifications (owner-corrected) | Tablet sound + **self-hosted ntfy** + email — free posture; WhatsApp stays free tap-to-chat — **PRD delta on FR-21/NFR-11 flagged** |
| Observability (owner-corrected) | Fully self-hosted: OTel → VictoriaMetrics + VictoriaLogs + Grafana OSS on the VPS |
| Backups (owner addition) | Daily local rotation + rclone → OneDrive, documented retention (DR-3-aligned); weekly restore test |
| Deployment (owner addition) | Docker Compose (app + Caddy 2.11 + builder + observability + ntfy) on a 2 GB droplet; Ansible = provision → harden → deploy → seed-restore |
| pdf.js | 2.16.x legacy pin (NFR-15 floor) in a sandboxed iframe; CVE containment documented |
| Patterns | snake_case everywhere; change_log/analytics event grammar; money as integer centimes; blocking CI budgets (Lighthouse + Playwright fold/axe/no-JS suites) |

**Three PRD deltas flagged for the edit pass:** (1) FR-13 → named accounts + manager flag; (2) staff auth = authenticator-code-only; (3) FR-21/NFR-11 WhatsApp leg → ntfy push.

---

### edit-prd (EP) — PRD Edit Pass (ARCH Delta Fold)

- **Status:** ✅ complete
- **Mode:** edit
- **Completed:** 2026-11-22
- **Steps completed:** E-1, E-2, E-3 (all)
- **Agent:** pm (John)
- **Output:** `_bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22.md` (updated in place — 4th editHistory entry appended)

**Three ARCH-flagged deltas folded (owner decisions, 2026-11-22):**

| # | Delta |
|---|---|
| 1 | FR-13 superseded — named staff accounts (boss, Chafika, Mohcine, the uncle + manager-created helpers); single `can_manage_users` flag held by boss + uncle; no RBAC; attribution on every catalog/order/account mutation |
| 2 | Staff auth = account name + 6-digit Google Authenticator code (TOTP-only, no staff passwords); owner keeps password + optional TOTP; per-account recovery (manager re-issued QR for lost phones; owner magic link + one-command SSH fallback) |
| 3 | FR-21/NFR-11 parrot channels: WhatsApp leg → self-hosted ntfy push; 60-second promise and three-channel count unchanged; WhatsApp stays free tap-to-chat (FR-22) + prefilled checkout (FR-18) |

**Consistency sweep landed:** §3 R2 summary, §3 out-of-scope RBAC rationale, §6 approach #1, §7 stack constraints, J-5 wording, NFR-17 credential inventory. Verified: no superseded clause ("two logins", parrot "WhatsApp + email") survives anywhere in the PRD. Validation reports (3) ignored as history per owner instruction.

---

### validate-prd (VP) — PRD Validation Run 3 (Post-Delta-Fold)

- **Status:** ✅ complete
- **Mode:** validate
- **Completed:** 2026-11-22
- **Steps completed:** V-1–V-13 (all)
- **Agent:** pm (John, validation-architect role)
- **Output:** `_bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22-validation-report-run3.md`
- **Inputs:** PRD (approved, post-fold) · product brief · architecture doc (user-added reference)

**Result: Pass** — all 12 systematic checks green; holistic 4/5 Good (top of band), 7/7 BMAD principles. The ARCH delta fold survived every audit: FR-13/FR-21 traces preserved, no superseded clause survives anywhere, scope and requirements agree on the channel identity.

**Two minor findings recorded for owner disposition (not fixed — settled content was out of bounds):** (1) team-size framing — §1/§2/§3/§6 still say "three-person shop" while FR-13 now names four catalog workers (boss, Chafika, Mohcine, the uncle) plus helpers; one clause reconciles; (2) FR-13's attribution criterion states the property without an in-row verification instrument (architecture enforces it via change_log.actor). Nits: SC-12 says "Gulf page" (pre-standardization), FR-13/DR-3/FR-29 cell density, §1 single-paragraph structure. Top-3 editorial improvements live in the report's Holistic section — candidates for a future micro edit pass; none block epics/stories.

---

### create-epics-stories (CE) — Epics & Stories Listing

- **Status:** ✅ complete
- **Mode:** create
- **Completed:** 2026-11-22
- **Steps completed:** 1–4 (all)
- **Agent:** pm (John)
- **Output:** `_bmad-output/planning-artifacts/epics.md`
- **Inputs:** PRD (approved, post-ARCH-fold — FR-13 named staff accounts + TOTP-only, FR-21/NFR-11 ntfy parrot) · architecture doc (its embedded §Architecture Validation Results treated as the authoritative validation findings — no separate ARCH validation report was produced, owner-confirmed) · UX design specification (Direction 1 locked) · run-3 PRD validation report (FR-13 split directive folded up front)

**Structure delivered: 6 user-value epics · 43 stories · all 32 FRs mapped · all 25 UX-DRs covered · zero placeholders**

| Epic | Title | FRs | Stories |
|---|---|---|---|
| 1 | The Five-Second Answer — Public Catalog Relaunch | FR-1..8, FR-32 | 11 — **Story 1.1 = repo init via the ARCH starter commands (the mandated first implementation story)**; FR-2 fold contract at 360×640 with desktop behavior explicit per story |
| 2 | The Five-Minute Edition — Frictionless Admin & Named Staff Accounts | FR-9..13 | 7 — **FR-13 split as directed: sign-in (2.1) / account management (2.6) / recovery (2.7)**; attribution spine wired from 2.1; NFR-12 timed trials anchored in 2.5 |
| 3 | The Seamless Inheritance — Legacy Migration & SEO Preservation | FR-14..16 | 4 — 301 map built + validated here; live cutover execution deferred to 4.6 |
| 4 | The Zero-Nephew Launch — Production Platform & Owner-Run Operations | none new (executes FR-14..16 live; owns NFR-4/5/6/7/9/13) | 6 — Ansible/deploy, observability trio, backups → OneDrive, external uptime probe, load tests, the launch itself |
| 5 | Orders Without Ceremony — Release 2 | FR-17..25 | 9 — ledger-first sequence (ledger usable via quick-add before web checkout); **CNDP declaration as a hard launch gate on 5.5**; ntfy parrot in 5.3; data lifecycle in 5.9 |
| 6 | Demand Creation & the Moat — Release 3 | FR-26..31 | 6 — behind the R2 metrics gate; search-inside behind its 50-book pilot exit criterion (≥ 80% top-3); raw text never exposed |

**Validation notes (step-04):** starter template → Story 1.1 confirmed; schema-per-story honored (`ingest_jobs` in 1.3, `staff_accounts` in 2.1, `orders` in 5.1 — no big-bang schema story); no rejected tech reintroduced; one forward-dependency blemish found (Story 1.7 referenced the R2 cart tray) and fixed in place.

---

### validate-architecture (VA) — Solution Architecture Validation (Independent)

- **Status:** ✅ complete
- **Mode:** validate
- **Completed:** 2026-11-22
- **Agent:** architect (Winston, validation role)
- **Output:** `_bmad-output/planning-artifacts/architecture-dalfk-ng-2026-11-22-validation-report.md`
- **Inputs:** architecture doc (validated independently — its embedded §Architecture Validation Results was **not** treated as authoritative) · UX spec + handoff · PRD (approved, post-fold) · `epics.md` · run-3 PRD validation report

**Result: Pass — READY FOR IMPLEMENTATION independently confirmed.** All five mandated deep-checks hold: the ≤ 1 MB / Lighthouse ≥ 90 / LCP ≤ 2.5 s budgets vs the chosen stack (est. ~300–500 KB worst-case compressed first view, blocking CI gates as mechanical law); the pdf.js 2.16 legacy pin vs the NFR-15 floor (externally verified — 2.16.105 is the last ES5-line release with bundled polyfills; current pdf.js legacy floor is Chrome 125+/Safari 18+); WCAG AA + Arabic screen-reader coverage at architecture level; FR-12's ~1–3 min stale-until-regenerated window (design sound, no UX-spec conflict; PRD-letter delta recorded); 2 GB droplet sizing under observability + media spikes (plausible but unbudgeted). All 18 NFRs verified to have enforcing mechanisms (cadence/home gaps noted). The FR-13 named-accounts + TOTP-only and FR-21/NFR-11 ntfy-parrot owner-corrected chains verified in three-way agreement (ARCH ↔ PRD ↔ epics) — **not drift**, per the charter.

**Findings:** none critical. **3 Important** (story rework before IR): (1) ntfy orders topic needs ACL + per-device tokens + payload minimization — Stories 5.3/4.1; (2) 2 GB droplet needs a memory budget + builder×ingest overlap rule — Stories 4.1/4.5; (3) the manual Arabic screen-reader pass + three-device pass has no story home for checkout/ledger (NFR-14's five pages) or R3 surfaces — Epic 5/6 hardening. **5 Minor** (FR-12 letter vs rebuild window; web-static serving attributed to both FastAPI and Caddy; ≤ 45 KB font sub-budget vs four above-fold weights; post-launch cadence homes — NFR-1 weekly prod Lighthouse, NFR-9 post-renewal TLS scan, pdf.js pin-review; NFR-15 floor citation provenance + app-runtime polyfill mechanism) + **5 nits** (incl. ARCH's own pre-fold remnants and the UX spec's two stale WhatsApp-parrot spots). Every finding carries its affected epic/story and a disposition ledger in the report.

---

### implementation-readiness (IR) — Implementation Readiness Assessment

- **Status:** ✅ complete
- **Mode:** validate
- **Completed:** 2026-11-22
- **Steps completed:** step-01..step-06 (all)
- **Agent:** architect (Winston, PM/SM traceability role per the workflow)
- **Output:** `_bmad-output/planning-artifacts/implementation-readiness-report-dalfk-ng-2026-11-22.md`
- **Inputs:** PRD (approved, post-fold) · UX spec + handoff · architecture doc · `epics.md` · VA validation report (its §9 Disposition Ledger a mandatory input) · run-3 PRD validation report (its two open minors a mandatory input)

**Result: READY — all four planning artifacts interlock; implementation may begin at Story 1.1.** Two-way traceability confirmed: 32/32 FRs covered (100%, zero orphans, zero invented FRs); every story traces back; all 18 NFRs carry enforcing mechanisms **and** homes; no rejected tech reintroduced (the ARCH rejections list scanned against every story); Story 1.1 = repo init via the ARCH starter commands, matching the dependency-ordered sequence 1:1; release gates correctly placed (R1→R2 decision gate → Epic 5; CNDP prior declaration as a hard checklist gate on 5.5; R2-metrics gate → Epic 6; 50-book OCR pilot exit criterion on 6.5). Epic quality review: no technical-only epics, no forward dependencies, schema-per-story, Given/When/Then throughout, zero critical violations.

**Disposition ledger fully resolved (owner-confirmed via the question tool, all nine decision points on the recommended paths):** 3 Important rework notes applied (VA-1 ntfy ACL + per-device tokens + payload minimization → 5.3/4.1; VA-2 memory budget + builder×ingest overlap rule → 4.1/4.5; VA-3 a11y-pass homes → **new Story 5.10 "R2 Release Gates" + Epic 6 R3 sign-off block — story count 43→44**); 5 Minor applied (VA-4 FR-12's regeneration window now contractual in the PRD — 5th editHistory entry; VA-5 Caddy `file_server` unified as the server of record — Stories 1.5/4.1 + ARCH; VA-6 font preload set decided — Naskh 700 + Sans 600; VA-7 production-check cadences homed on 4.4/4.6 + ARCH scheduled-jobs row; VA-8 polyfill stance on 1.1 + iOS 12 hydration check on 1.11 + ARCH citations/floor provenance/React 18 fallback); nits N1–N3 applied (ARCH supersession annotations; UX parrot spots → ntfy; UX `#BE1348`), N4 recorded as an implementation note (search result pages noindex); the two run-3 PRD minors resolved (§1 team gloss — the uncle is family hands on the accounts holding the flag; FR-13's attribution criterion now "verified by change-log inspection"); five same-family spots found during the IR's full-document reads fixed in the UX spec, the handoff left as history. All edited artifacts carry dated `editNote` frontmatter pointing back to the IR report; post-fold verification greps clean.

---

## Pending / Available Next Steps

| Workflow | Code | Phase | Notes |
|---|---|---|---|
| Quick Dev | QD | 4-implementation | For one-off tasks; not recommended for the catalog rewrite itself |
| Party Mode | PM | anytime | Multi-perspective review of any artifact |

**Owner sequencing note (updated 2026-11-22, post-IR):** the planning chain is complete, independently validated, and now implementation-ready — brief → PRD (approved, post-fold, 5 editHistory entries) → UX spec → architecture → epics & stories (`epics.md`, **44 stories** post-IR) → architecture validation report (VA, Pass) → **implementation readiness report (IR, READY confirmed, 2026-11-22 — all VA/run-3 findings dispositioned and folded)**. The next workflow is **Sprint Planning** against the final story inventory (6 epics · 44 stories · all 32 FRs mapped); implementation then begins at **Story 1.1 (repo initialization via the ARCH starter commands)** per the architecture's dependency-ordered sequence. The presentation mockup set for the owner's uncle (main pages, mobile + desktop) remains a parallel post-planning action, buildable against settled UX, architecture, and story contracts.
