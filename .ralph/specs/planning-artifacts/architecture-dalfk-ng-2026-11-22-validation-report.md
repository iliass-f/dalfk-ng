---
date: 2026-11-22
validator: architect (Winston, validation role)
mode: validate
workflowType: 'architecture-validation'
project_name: 'dalfk-ng'
status: 'complete'
target: _bmad-output/planning-artifacts/architecture-dalfk-ng-2026-11-22.md
inputDocuments:
  - _bmad-output/planning-artifacts/ux-design-specification-dalfk-ng-2026-11-22.md
  - _bmad-output/planning-artifacts/ux-design-workflow-handoff.md
  - _bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22.md
  - _bmad-output/planning-artifacts/epics.md
  - _bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22-validation-report-run3.md
---

# Architecture Validation Report — dalfk-ng (2026-11-22)

**Target:** `_bmad-output/planning-artifacts/architecture-dalfk-ng-2026-11-22.md` (status: complete; self-validated "READY FOR IMPLEMENTATION")
**Mode:** independent validation — the architecture doc's embedded §Architecture Validation Results was **not** treated as authoritative for this pass; every claim below was re-derived from the architecture document, the UX specification + handoff, the approved post-ARCH-fold PRD, the epics/stories listing, and external verification.
**Charter:** findings only. The architecture doc, UX spec, PRD, and epics.md were **not modified**. Every finding names its affected epic(s)/story(s); findings without story impact are recorded for the edit backlog; findings with story impact carry an explicit rework note so they can be fixed before Implementation Readiness.
**Focus:** the architecture vs the UX spec's performance and a11y constraints, the five mandated deep-checks, and NFR-mechanism completeness.

---

## Verdict

**PASS — READY FOR IMPLEMENTATION confirmed.** The architecture's core decisions compose without contradiction and every FR and NFR traces to an enforcing mechanism. The self-assessment survives independent scrutiny on the load-bearing parts: the prerender/builder shape, the performance budget as mechanical law, the watermark-at-ingest invariant, the named-accounts/TOTP-only auth model, the migration + cutover machinery, and the Zero-Nephew ops posture.

3 Important and 5 Minor findings are recorded below. None reopens an architectural decision; the Important three are (a) a missing access-control mechanism on the ntfy orders topic, (b) an unbudgeted memory-risk envelope on the 2 GB droplet, and (c) story-level gaps in the per-release manual accessibility passes. All three are additive mechanisms or story rework notes — the right place to fix them is before/at Implementation Readiness, not by rewriting the architecture.

---

## 1. Coherence Validation ✅ (with two internal-consistency nits)

**Decision compatibility.** The stack composes: RRv7 framework mode with `ssr:false` + `prerender` produces plain static HTML + assets + `.data` files served behind Caddy; SQLite WAL with strict one-writer discipline (every write through FastAPI; the builder reads via `/api/internal/*`, never the file); Tailwind v4's first-party Vite plugin inside the RRv7 toolchain; the observability trio (VictoriaMetrics / VictoriaLogs / Grafana) all ingest OTLP natively so no collector process is needed; ntfy is a single Go binary joining the same Compose file. Version claims spot-checked externally: **pdf.js current stable is v6.4.x with a legacy floor of Chrome 125+/Safari 18+ (since May 2026; previously Chrome 118+/Safari 16.4+)** — the architecture's "Chrome 110+/Safari 16.4+" citation is stale, but the direction (far above the NFR-15 floor, therefore justifying the 2.16 pin) is not just intact, it is strengthened. The **pdf.js 2.16.x pin itself verified sound**: 2.16.105 is the last ES5-line release, its legacy build ships bundled polyfills (e.g. `Array.prototype.at`, confirmed present since 2.15.349), and CVE-2024-4367 (< 4.2.67) is accurately scoped — 2.16.x is in the affected range and the documented containment (sandboxed same-origin iframe + strict CSP, trusted staff-sourced scans only, opt-in on tap) is the correct posture for this threat model.

**Pattern consistency.** snake_case spans DB → API → TS → localStorage; one event grammar spans both log tables; the enforcement rules echo the UX spec's blocking review checklist; every decision's home in the tree is unambiguous (four deployable units, two planes, one database).

**Structure alignment.** Boundaries are enforceable (import rules, lint, CI header tests): `packages/ui` never imports from apps; services own `change_log` writes; repositories own SQL only; the ingest pipeline is the only writer of the media volume; Alembic is the only schema mutator.

**Two internal-consistency nits (doc hygiene, not drift):**

- **VA-N1.** The architecture's own early sections retain pre-fold phrasing — the Requirements Overview says "at most two shared logins" and the Binding-stack-decisions paragraph says "at most two logins" — while the Authentication section explicitly supersedes that model (named staff accounts, TOTP-only) and the PRD was correctly folded. This is *not* drift (see §6: agreement verified across ARCH ↔ PRD ↔ epics); it is stale summary text in the doc's own overview. Edit backlog: annotate those two clauses as historical/superseded.
- **VA-N5.** Web-static/media serving is attributed both ways inside the doc (see VA-5, below) — FastAPI in the starter rationale and Data row, Caddy in the Integration Points line and Caddyfile comment. One of them is the real design; the doc currently says both.

---

## 2. Requirements Coverage Validation ✅

**Functional coverage.** All 32 FRs trace to architectural decisions and to epics/stories (confirmed against epics.md's FR Coverage Map — zero orphans). Cross-checked the three highest-risk compositions: FR-2's fold contract lands as a blocking Playwright suite at 360×640 over a 50-title fixture set plus every larger breakpoint (Stories 1.6/1.11); FR-10/FR-15's watermark invariant is one shared pipeline with migration routed through it, per-ingest 100% verification plus the monthly 5% audit job (Stories 1.3/3.2); FR-16's single-hop 301 map is generated, validated by crawl, and executed live in the rehearsed cutover runbook (Stories 3.3/3.4/4.6).

**Non-functional coverage — every NFR has an enforcing mechanism.** Full audit:

| NFR | Enforcing mechanism in ARCH + epics | Status |
|---|---|---|
| NFR-1 (Lighthouse ≥ 90) | Blocking CI gate on home/catalog/10 book-page fixtures (1.11); launch verification (4.6) | ✅ merge-time; ⚠️ **weekly-in-production cadence has no mechanism/home → VA-7** |
| NFR-2 (≤ 1 MB first view) | Blocking ≤ 1 MB network-capture CI gate (1.11) | ✅ |
| NFR-3 (LCP ≤ 2.5 s) | Blocking CI gate under simulated mobile throttling (1.11) | ✅ |
| NFR-4 (p95 ≤ 200 ms @ 100 conc.) | Pre-launch load test (4.5); static-file serving shape | ✅ but see VA-5 (serving attribution affects headroom) and VA-2 (memory under load) |
| NFR-5 (search p95 ≤ 1 s) | FTS5 + load test at full migrated scale (1.9 + 4.5) | ✅ |
| NFR-6 (99.5% uptime) | Free external prober (5-min) + on-box Grafana plane (4.4) | ✅ |
| NFR-7 (backups + weekly restore test) | SQLite online-backup + rclone→OneDrive + automated weekly restore test + admin status (4.3) | ✅ |
| NFR-8 (watermark 100% + 5% audit) | Ingest invariant + per-ingest check + `services/media/audit.py` monthly job (1.3, 3.2) | ✅ |
| NFR-9 (A-grade auto TLS) | Caddy by configuration; external TLS scan at launch (4.6) | ✅ launch; ⚠️ **after-each-renewal scan has no mechanism/home → VA-7** |
| NFR-10 (upload validation) | Magic-byte sniffing + Pillow/pikepdf parse verification + body limits (1.3) | ✅ |
| NFR-11 (3 channels ≤ 60 s) | ntfy + SMTP-via-jobs-table, server-side on creation; 10-order measurement protocol (5.3) | ✅ but the channel itself carries a privacy gap → VA-1 |
| NFR-12 (≤ 5 min entry) | Timed trials per NFR protocol (2.5; re-verified on 3 real editions at 4.6) | ✅ |
| NFR-13 (zero-developer ops) | deploy.sh/restore.sh wrappers, bilingual runbooks, self-serve auth recovery (2.7, 4.x) | ✅ (measurement is inherently the owner's count) |
| NFR-14 (WCAG AA + Arabic SR pass) | Contrast-verified tokens, logical-properties law, axe-core blocking, forced-colors invariant, dialog patterns | ✅ for R1 pages (1.11); ⚠️ **manual pass on checkout + ledger unowned in Epic 5 → VA-3** |
| NFR-15 (device floor) | Vite build.target pinned + pdf.js 2.16 legacy pin + three-device manual pass (1.11) | ✅ empirically; ⚠️ citation + polyfill nuances → VA-8 |
| NFR-16 (no-JS crawl, 100 URLs) | Prerender by construction + scripted crawl, monthly (1.11) | ✅ |
| NFR-17 (minimal data, 1-action deletion, backup propagation) | Schema inventory + retention service + deletion path + documented backup retention windows (5.9, 4.3) | ✅; VA-1 touches the same regime from the notification plane |
| NFR-18 (Arabic strings + RTL) | `strings.ts` law + logical-properties law + lint | ✅ mechanically; native-speaker sign-off pass is folded into R1 release evidence |

**Domain requirements.** DR-1 enforced at ingest and audited; DR-2 nothing in the architecture produces text; DR-3 CNDP gate is a hard R2 launch-gate item (Story 5.5) — with VA-1 as the one gap in the DR-3 perimeter; DR-4 the confirmation-promise copy is a binding string; DR-5/6 RTL invariants + archive framing carried in the component law.

---

## 3. Deep-Check Results (the five mandated focus areas)

### 3.1 Performance trio vs the chosen stack — HOLDS

Estimated compressed first view on a book page under the architecture's own rules (prerendered HTML ~30–60 KB, purged Tailwind 15–40 KB, entry JS with React 19 + RRv7 runtime and the landed route chunk ~120–200 KB gz, fonts 45–160 KB depending on the VA-6 resolution, cover WebP 30–80 KB): **~300–500 KB worst case — roughly half the ≤ 1 MB budget**, with the CI network capture as the mechanical guard so the estimate never silently rots. LCP ≤ 2.5 s is structurally credible: the LCP candidate is the cover image, above-fold JS is deferred, overlays (CartSheet, JacketPairViewer, SummaryReader, pdf.js) are behind dynamic imports, and `font-display: swap` never blocks first paint. Lighthouse ≥ 90 rests on prerendered content + lazy hydration, which also protects TBT. Two budget nuances recorded as findings: the font sub-budget (VA-6) and the floor/polyfill mechanism (VA-8). The UX spec's own rules (no above-fold framework runtime blocking, explicit image dimensions, inline SVG not icon fonts) are all carried into architecture law verbatim.

### 3.2 pdf.js 2.16 legacy pin vs the NFR-15 device floor — SOUND (one stale citation)

Verified externally: 2.16.105 is the last ES5-line pdf.js; its legacy build bundles polyfills and was the standard old-browser pin; current pdf.js (v6.4.x) legacy requires Chrome 125+/Safari 18+ (raised from 118+/16.4+ in May 2026), far above the floor — the pin decision is correct and the containment documented for CVE-2024-4367 is accurate. The architecture's citation of "Chrome 110+/Safari 16.4+" for current pdf.js is stale (nit, folded into VA-8). The one real nuance is the app-runtime floor mapping, not pdf.js: see VA-8.

### 3.3 WCAG 2.1 AA + Arabic screen-reader coverage — architecture real, story-level gap in R2/R3

The architecture carries the full UX a11y contract into law: contrast-verified token set (all ratios pre-measured), never-color-alone rule, logical-properties-only as a review-blocking bug, per-component Arabic `strings.ts`, forced-colors in the cross-cutting invariants, the WCAG 2.1 dialog pattern on all three overlays, axe-core as a blocking CI gate, and the manual Arabic screen-reader pass named on NFR-14's five pages. Epic 1 enforces all of it (Story 1.11). The gap: NFR-14's five pages include **checkout and ledger**, which ship in Epic 5 — and no Epic 5 story runs the manual VoiceOver/TalkBack pass or the three-device pass. Epic 6's new public surfaces (radar, publish-with-us) have the same hole. → VA-3.

### 3.4 FR-12 freshness (~1–3 min stale-until-regenerated) vs the UX spec — design sound; contract wording is the finding

Checked the UX spec for any promise the rebuild window would break: none found. The stock chip is defined as "a static truth, not a spinner" — a statement about waiting, not freshness; the feedback rules say "everything is already true on arrival," satisfied by prerendering; Journey 5's publish → "Live on the site" lands within the same 1–3-minute window that NFR-12's < 5-minute entry budget already tolerates; and the UX spec never states a stock-freshness latency. So there is no architecture-vs-UX conflict. There *is* a PRD-letter issue: FR-12's acceptance says "reflected on the public page **on next load**", the architecture's caching bullet claims short-TTL/ETag makes that "hold" (it does not — TTL/ETag only accelerates pickup of the **regenerated** page; regeneration is the bottleneck), and the architecture's own validation section honestly records the ~1–3-minute nuance it accepted. Unlike FR-13/FR-21, this semantic change was never flagged as a PRD delta for the edit pass; the epics encode the architecture's semantics ("on next load within the rebuild window" — Stories 1.5, 2.3). → VA-4. Verdict on the design itself: event-triggered full rebuild is the right boring answer for a write-rare catalog, and the recorded pull-forward trigger (targeted regeneration past ~5-minute rebuilds) is the right escape hatch.

### 3.5 2 GB droplet under the observability stack + media-processing spikes — plausible but unbudgeted

Resident set on the droplet: FastAPI app (which *contains* the ingest ProcessPoolExecutor — Ghostscript/Pillow spikes happen inside the app container), Caddy, the Node builder container (a full `react-router build` over the whole catalog on every debounced event; targeted regeneration is explicitly deferred), VictoriaMetrics, VictoriaLogs, Grafana, ntfy, plus Docker/OS overhead. A "~$12/mo class" 2 GB droplet is 1-vCPU territory with roughly 0.5–0.7 GB of headroom over the observability baseline. The dangerous coincidence — a full Node rebuild (hundreds of prerendered pages) overlapping a Ghostscript downsampling pass on a 50 MB scan — can OOM the box, and the OOM-kill lands on the one writer or mid-write builder, the two processes the one-writer discipline most needs alive. The architecture acknowledges the sizing ("1 GB is too tight") but names no memory budget, no per-service limits, no swap policy, and no builder×ingest overlap rule; Story 4.5's load test exercises the right CPU questions and the wrong coincidence (ingest during traffic, not rebuild during ingest). → VA-2.

---

## 4. Findings

Severity scale: **Critical** (blocks implementation) — none. **Important** (fix before/at IR; additive mechanism or story rework). **Minor** (record and fold; no reopening). Per the charter, each finding names affected epics/stories: story impact ⇒ rework note; no story impact ⇒ edit backlog.

### VA-1 (Important — privacy/security): the ntfy orders topic broadcasts order data with no access-control mechanism

**Evidence.** ARCH §API & Communication, parrot row: "staff install the ntfy Android app, subscribe to the orders topic, get instant pocket alerts." The same topic also carries Grafana alerts. No authentication, ACL, or payload-minimization rule appears anywhere in the architecture doc or in Story 5.3. ntfy topics on a reachable server are public-by-default and topic names are guessable strings; the push payload for an order would naturally carry exactly the DR-3/NFR-17 minimized set (name, phone, city, note) — meaning the strictest data-perimeter in the design (delete-in-one-action, 24-month anonymization, no third-party trackers) would be sidestepped by a broadcast channel.

**Analysis.** This is a mechanism gap, not a design rejection — self-hosted ntfy remains the right free-posture choice. ntfy supports per-topic ACLs and token auth; the fix is configuration plus one rule about payloads.

**Story impact (rework note).**
- **Epic 5, Story 5.3** — add acceptance criteria: the orders topic is ACL-protected (per-device access tokens issued at enrollment; unauthenticated subscribe/publish → 403); the push payload is minimized (order id + Arabic "طلب جديد" — customer details are read from the Ledger, not the notification); the 10-order 60-second measurement runs against the protected topic.
- **Epic 4, Story 4.1** — add: ntfy auth config (user/token database) provisioned by the Ansible role; Caddy exposes the ntfy endpoints only as required for authenticated device subscribe/publish.

**Edit backlog (ARCH).** One clause in the parrot row: "orders topic is ACL-protected with per-device tokens; payloads minimized per DR-3."

---

### VA-2 (Important — resource architecture): no memory budget or overlap control on the 2 GB droplet

**Evidence.** ARCH sizing note: "plan a 2 GB droplet (~$12/mo class); 1 GB is too tight"; hosting row lists the full resident set (app, Caddy, builder, VictoriaMetrics, VictoriaLogs, Grafana, ntfy); the media pipeline executes in-process (asyncio worker + ProcessPoolExecutor inside the FastAPI app); prerendering is a **full** rebuild per debounced event with targeted regeneration explicitly deferred. No memory limits, swap policy, or builder/ingest overlap rule anywhere. Story 4.5 asserts page serving stays within budget when "ingest jobs run concurrently with traffic" — it does not cover a rebuild-during-ingest coincidence or OOM behavior.

**Analysis.** 2 GB remains defensible *with* controls; the failure mode is not "slow" but "the OOM-killer picks the FastAPI process," which is the worst possible pick under the one-writer discipline.

**Story impact (rework note).**
- **Epic 4, Story 4.1** — add acceptance criteria: per-service `mem_limit`s in compose (with the app's limit sized above the ingest spike), a swap file provisioned on the droplet by Ansible, and a Node heap cap (`--max-old-space-size`) on the builder; optionally a scheduler rule that the builder defers while ingest jobs are processing.
- **Epic 4, Story 4.5** — add a load scenario: a full rebuild triggered during a large-summary ingest, asserting no OOM kills and no page-serving budget breach.

**Edit backlog (ARCH).** Add a memory-budget row (or a sizing note extension) naming the droplet's RAM envelope, the documented fallback (vertical bump to 4 GB — consistent with the existing "vertical droplet bump only if measurement demands" scaling stance), and the overlap rule.

---

### VA-3 (Important — story coverage of NFR-14/15): the manual Arabic screen-reader pass and three-device pass have no home for R2/R3 pages

**Evidence.** NFR-14 (PRD): "manual keyboard and Arabic screen-reader pass on home, book, author, **checkout, and ledger** pages." UX spec §Accessibility Strategy + UX-DR12/DR25: same five pages, VoiceOver (iOS Safari) + TalkBack (Android Chrome), per release. The architecture names the duty faithfully (§Technical Constraints: "a manual Arabic screen-reader pass on five key pages"). Epics: Story 1.11 runs the full manual pass on home/book/author; **no Epic 5 story runs it on checkout or ledger**, and neither Epic 5 nor Epic 6 carries any device-pass or release-hardening story — the epics' NFR-homes table maps NFR-14/15 only to the *automated* per-story gates (axe-core, string tables, logical properties).

**Analysis.** The gap is epics-side, not architecture-side; if unfixed, R2 would ship having never exercised NFR-14's own letter on two of its five named pages — the pass "most projects skip."

**Story impact (rework note).**
- **Epic 5** — either add a release-hardening story mirroring 1.11 ("R2 gates: axe-core on new routes, Arabic screen-reader pass on checkout + ledger, three-device pass, reflow/forced-colors") or extend Stories 5.2 (ledger pass) and 5.5 (checkout pass) with explicit VoiceOver/TalkBack criteria.
- **Epic 6** — same treatment for its public surfaces (radar, publish-with-us, campaign landing) as part of its release sign-off.

**Edit backlog.** None (architecture already carries the duty correctly).

---

### VA-4 (Minor — contract semantics): FR-12's "reflected on next load" vs the accepted rebuild window — an unflagged PRD-letter delta

**Evidence.** PRD FR-12 acceptance: "A state change is reflected on the public page **on next load**." ARCH caching bullet: "short-TTL/ETag HTML … so FR-12's 'reflected on next load' holds" — overclaims; regeneration (~1–3 min debounced full rebuild) is the bottleneck, and the ARCH's own validation section honestly records that ("they can be 1–3 minutes old"). The ARCH flagged exactly three PRD deltas for the edit pass (FR-13, staff TOTP, FR-21); this fourth semantic change was accepted but never proposed for the PRD. Epics encode the architecture's semantics (Story 1.5: "reflected publicly within the rebuild window (~1–3 min at catalog size — FR-12's freshness contract)"; Story 2.3 likewise). UX spec: no conflicting expectation (see §3.4).

**Analysis.** The design is right; the divergence is between the PRD's bare letter and everything downstream of it. Left unresolved it is exactly the kind of letter-vs-implementation gap Implementation Readiness exists to catch.

**Story impact.** None for rework — Stories 1.5/2.3 already encode the correct, honest semantics.

**Edit backlog.** (a) PRD micro-edit: FR-12 acceptance → "reflected on the public page on next load after the regeneration window (target ≤ ~3 minutes at catalog size)"; (b) one-line ARCH correction so the caching bullet agrees with the doc's own recorded nuance; (c) add an explicit IR checklist line confirming the accepted semantics.

---

### VA-5 (Minor — internal consistency + NFR-4 headroom): web-static/media serving is attributed to both FastAPI and Caddy

**Evidence.** ARCH starter rationale #1: "one Python process (FastAPI) **serving static files, media**, and the API behind Caddy"; ARCH Data row: "the static volume **FastAPI serves**"; ARCH Integration Points: "builder container → `data/web-static` → **Caddy**"; Caddyfile comment: "auto-TLS, headers, **media long-cache**, noindex." The stories inherit the split: Story 1.5 ("the static volume FastAPI serves") vs Story 4.1 (Caddy owns HTML short-TTL/ETag and media long-cache headers).

**Analysis.** Both cannot be the serving path of record. On a 1-vCPU-class droplet, NFR-4's p95 ≤ 200 ms @ 100 concurrent is materially safer with Caddy `file_server` serving web-static + media directly (headers set at the proxy as the doc already promises) and FastAPI remaining API + admin only; Python-mediated static serving is the weakest link under concurrency. Either answer works, but the doc must say one thing, and the two stories must agree.

**Story impact (rework note).** **Epic 1, Story 1.5** and **Epic 4, Story 4.1** — align both to a single server-of-record (recommended: Caddy `file_server` for `web-static` + media; FastAPI API-only), keeping Story 4.5 as the empirical gate either way.

**Edit backlog (ARCH).** Unify the three attributions into one sentence.

---

### VA-6 (Minor — budget arithmetic): the ≤ 45 KB above-fold font sub-budget vs four above-fold weights

**Evidence.** UX spec: "Preload the two weights actually used above the fold (**Naskh 400/700** for the title, **Sans 400/600** for the CTA) … Target: ≤ 45 KB for the above-fold font payload." That is four subset files, not two; the architecture and Story 1.4 compress it to "two preloaded weights … ≤ 45 KB." Arabic-range woff2 subsets of the Noto faces typically run ~20–45 KB per weight — four weights plausibly total ~80–160 KB, over the 45 KB sub-budget while still comfortably inside the ≤ 1 MB parent budget.

**Analysis.** Either the preload set or the sub-budget must give, and the choice should be made in the story, not discovered in CI. The parent budget is safe either way; the risk is a criterion that can false-fail, or a contract that silently narrows the UX spec's four-weight list.

**Story impact (rework note).** **Epic 1, Story 1.4** — acceptance criteria should (a) name the exact preload set (the UX spec's four, or a decided subset), (b) assert the *measured* compressed payload, and (c) state the fallback: trim preloads and accept `font-display: swap` on secondary weights, or re-baseline the sub-budget explicitly while keeping the ≤ 1 MB first-view gate.

**Edit backlog (ARCH).** Replace "two preloaded weights" with the UX spec's actual weight list (or record the decided subset).

---

### VA-7 (Minor — post-launch cadences): three named recurring verifications have no mechanism and no story home

**Evidence.** NFR-1: "measured by Lighthouse CI at launch **and weekly in production**" — the architecture's CI row is merge-time only and Story 4.6 verifies launch day only; no weekly production job exists anywhere. NFR-9: "measured by an external TLS scan at launch **and after each renewal**" — only the launch scan is owned (4.6). ARCH pdf.js row: "a **scheduled pin-review task** re-evaluates whenever the NFR-15 device floor rises" — scheduled where, by whom? No story carries it. (Contrast: the monthly no-JS crawl has a home — Story 1.11 "scheduled monthly from here.")

**Story impact (rework note).** **Epic 4** — add a scheduled production-checks criterion to the monitoring plane (Story 4.4) or the launch checklist (4.6): host-cron beside the backup scripts running (a) the weekly production Lighthouse capture, (b) a TLS-grade scan on Caddy's renewal event (renewal hook or post-renewal cron), (c) the pdf.js pin-review tickler against the NFR-15 floor.

**Edit backlog (ARCH).** Extend the Scheduled-jobs row (currently anonymization + `quick_check` + backup cron) with the production-check cadence.

---

### VA-8 (Minor — verification nuance): the NFR-15 floor mapping rests on an unverified citation and a syntax-vs-API gap

**Evidence.** The architecture claims RRv7's "**documented** browser floor (Chrome 71 / Safari 12.1 / iOS 12.2 / Firefox 65)" matches the NFR-15 matrix. External verification could not locate such a published React Router v7 matrix; those exact numbers correspond to the **ES2018 + `globalThis` baseline** (Chrome 71, Edge 79, Safari 12.1, iOS 12.2, Firefox 65). Independently: (a) pinning Vite `build.target` makes esbuild **downlevel syntax only** — it adds no API polyfills, so any post-ES2018 API used by React 19 / RRv7's own shipped runtime fails at runtime on floor browsers unless a polyfill mechanism (plugin-legacy-class core-js) is in the build — the pdf.js leg is protected by the 2.16 legacy pin's bundled polyfills, but the main app bundle has no equivalent named mechanism; (b) NFR-15's letter says **iOS 12+** while the cited floor is iOS **12.2** (12.0/12.1 lack `globalThis`); (c) the "current pdf.js legacy = Chrome 110+/Safari 16.4+" citation is stale (now Chrome 125+/Safari 18+ — conclusion unaffected, see §3.2). Mitigations already in place: Story 1.11's three-reference-device pass and fold suite empirically verify the floor at acceptance, and prerendered content is fully readable without JS (NFR-16), so the realistic failure mode is degraded interactivity on never-updated devices, not a blank page.

**Story impact (rework note).** **Epic 1, Story 1.1** — name the app-runtime polyfill mechanism for the floor browsers (or record the deliberate "prerender-first, interactivity enhanced" stance so it is a decision, not an accident). **Epic 1, Story 1.11** — add an explicit hydration smoke check on the iOS 12 reference device (the pass already covers the 2016 Android).

**Edit backlog (ARCH).** Correct the pdf.js-current citation; state the provenance of the RRv7 floor numbers (ES2018+globalThis baseline) or the actual doc source; record **React 18 as the documented fallback** if React 19's runtime floor proves higher on the reference devices — RRv7 supports both, which makes this a configuration swap, not an architectural change.

---

### Nits (no story impact — edit backlog only)

- **VA-N1.** ARCH's own early sections (Requirements Overview; Binding-stack decisions) retain pre-fold "at most two shared logins" phrasing, superseded three sections later by the Auth table. Doc hygiene only — **verified not drift** (see §6).
- **VA-N2.** The UX spec retains two stale parrot references — Journey 4's mermaid node "Parrot sounds on tablet + WhatsApp + email — within 60s" and Feedback Patterns' "every order creates three notifications (sound, WhatsApp, email)" — both predate the ARCH ntfy correction. ARCH/PRD/epics are aligned on ntfy; Story 5.3 is explicit. UX-doc micro-edit backlog.
- **VA-N3.** The UX spec's Executive Summary still cites the ≈ #A02B4C approximation while its own Color System declares the sampled #BE1348 authoritative. ARCH and epics correctly carry #BE1348 (UX-DR1). UX-doc micro-edit backlog.
- **VA-N4.** UX spec Search patterns call the query-in-URL results page "shareable, crawlable" while the architecture (correctly) renders results dynamically via `/api/search`. Recommend explicitly de-scoping result-page indexing (or nofollow) at implementation to avoid thin/duplicative-content indexing; note only.
- **VA-N5.** (Recorded under Coherence, repeated here for the backlog's sake) the web-static serving attribution split — see VA-5.

---

## 5. Implementation Readiness Validation ✅

Decisions are documented with versions (spot-checked externally where the deep-checks depended on them); the nine named conflict-point categories are each settled with examples and anti-patterns; the project tree is complete to route/service/file specificity; boundaries are lint- and import-enforceable; the dependency-ordered implementation sequence maps cleanly onto the epics (repo init = Story 1.1 as the mandated first story, schema-per-story honored, no rejected technology reintroduced in any story). The epics' Additional Requirements section faithfully carries the architecture law — including the rejections list — so implementation agents inherit one coherent rulebook.

**Residual risks for IR to verify as folded:** VA-1/VA-2/VA-3 (mechanism + story rework), VA-5/VA-6 (one-line alignments), VA-7/VA-8 (cadence homes + floor provenance), VA-4 (PRD letter).

---

## 6. Owner-Corrected Decisions — Verified Agreement (Not Drift)

Per the validation charter, the architecture document is the **source** of the two owner corrections, and the post-fold PRD is the governing text. Independently verified — these are **not** flagged as drift:

1. **FR-13 named staff accounts + TOTP-only auth.** ARCH §Authentication (named accounts, single `can_manage_users` flag held by boss + uncle, pyotp TOTP-only for staff, Argon2id owner password + optional TOTP, per-account recovery) ↔ PRD FR-13 post-fold text (identical model, recovery paths, and flag semantics) ↔ epics (Story 2.1 sign-in / 2.6 account management / 2.7 recovery, split per the run-3 directive; attribution spine wired from 2.1). Full three-way agreement; no superseded clause survives in the PRD (run-3 consistency sweep confirmed; spot-reconfirmed here).
2. **FR-21/NFR-11 parrot channels = tablet sound + self-hosted ntfy push + email.** ARCH §API parrot row ↔ PRD §3 R2 / §7 / NFR-11 ↔ epics Story 5.3. WhatsApp remains the free tap-to-chat + prefilled-checkout path (FR-18/FR-22) everywhere. The only residual "WhatsApp-as-parrot" text lives inside the UX spec's two pre-correction spots (VA-N2) — recorded as UX-doc hygiene, not as architecture drift.

---

## 7. Architecture Completeness Checklist (independent)

**✅ Requirements analysis** — 32 FRs + 18 NFRs + 6 DRs independently re-traced; constraint density (budgets, RTL, floor devices, compliance) represented in cross-cutting concerns.
**✅ Architectural decisions** — versions documented (two citations corrected via VA-8's edit-backlog items); all four named open items (prerender mechanism, cart persistence, media pipeline, OCR index constraint) resolved in-document.
**✅ Implementation patterns** — nine conflict points settled with examples, anti-patterns, and mechanical lint verification.
**✅ Project structure** — complete tree; boundaries; integration points; requirement-to-structure mapping verified against the epics' homes.

---

## 8. Readiness Assessment

**Overall status: READY FOR IMPLEMENTATION — confirmed.** Confidence: **high**, unchanged from the document's own claim, but now independently grounded: the three biggest constraints (FR-2 fold + budgets, watermark invariant, migration/SEO) each carry an explicit mechanism and a named verification, and the two riskiest resource questions (NFR-4 serving path, 2 GB memory envelope) have identified fixes that are additive, not structural.

**Key strengths (re-affirmed):** one-writer discipline with an attributed change log; the performance trio as blocking mechanical law; a zero-recurring-cost operating posture with the honest uptime caveat resolved (external probe); a single media pipeline enforcing the moat from the first byte; every owner correction folded with its PRD delta flagged (save the one recorded as VA-4).

**Conditions before/at Implementation Readiness:** fold the three Important findings' story rework notes (VA-1 → 5.3/4.1; VA-2 → 4.1/4.5; VA-3 → Epic 5/6 hardening), take the five Minor items as one-line story/backlog edits, and carry VA-4 into the PRD edit backlog or accept it explicitly at IR. Nothing in this list blocks starting Story 1.1.

---

## 9. Disposition Ledger (per the validation charter)

| Finding | Story impact | Disposition |
|---|---|---|
| VA-1 ntfy topic ACL + payload minimization | Yes — 5.3, 4.1 | Rework note — fix before IR; ARCH clause → edit backlog |
| VA-2 memory budget + overlap rule | Yes — 4.1, 4.5 | Rework note — fix before IR; ARCH row → edit backlog |
| VA-3 R2/R3 manual a11y pass homes | Yes — Epic 5 (5.2/5.5 or new hardening story), Epic 6 | Rework note — fix before IR |
| VA-4 FR-12 letter vs rebuild window | No (1.5/2.3 already correct) | PRD micro-edit backlog + ARCH one-liner + IR checklist |
| VA-5 static-serving attribution | Yes — 1.5, 4.1 (wording alignment) | Rework note — pick server of record; ARCH unify → edit backlog |
| VA-6 font sub-budget vs four weights | Yes — 1.4 | Rework note — name set + measured payload + fallback; ARCH wording → edit backlog |
| VA-7 post-launch cadence homes | Yes — Epic 4 (4.4/4.6) | Rework note — scheduled production checks; Scheduled-jobs row → edit backlog |
| VA-8 floor citation + polyfill mechanism | Yes — 1.1, 1.11 (small) | Rework note — name mechanism + device hydration check; citations/fallback → edit backlog |
| VA-N1..N5 | None | Edit backlog (ARCH ×2, UX spec ×3, implementation note ×1) |

**Next step in the chain (unchanged):** Implementation Readiness (IR) → Sprint Planning → implementation begins at Story 1.1 (repo init via the ARCH starter commands).

*Findings only — the architecture document, UX specification, PRD, and epics.md were not modified by this validation run.*
