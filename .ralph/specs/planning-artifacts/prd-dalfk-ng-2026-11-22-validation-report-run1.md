---
validationTarget: '_bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22.md'
validationDate: '2026-11-22'
inputDocuments: [_bmad-output/planning-artifacts/product-brief-dalfk-ng-2026-11-22.md, _bmad-output/brainstorming/brainstorming-session-2026-11-22-0014.md]
validationStepsCompleted: [step-v-01-discovery, step-v-02-format-detection, step-v-03-density-validation, step-v-04-brief-coverage-validation, step-v-05-measurability-validation, step-v-06-traceability-validation, step-v-07-implementation-leakage-validation, step-v-08-domain-compliance-validation, step-v-09-project-type-validation, step-v-10-smart-validation, step-v-11-holistic-quality-validation, step-v-12-completeness-validation]
validationStatus: COMPLETE
holisticQualityRating: '4 - Good'
overallStatus: 'Warning'
---

# PRD Validation Report

**PRD Being Validated:** _bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22.md
**Validation Date:** 2026-11-22

## Input Documents

- PRD: _bmad-output/planning-artifacts/prd-dalfk-ng-2026-11-22.md (status: draft-for-review)
- Product Brief: _bmad-output/planning-artifacts/product-brief-dalfk-ng-2026-11-22.md
- Brainstorming Session: _bmad-output/brainstorming/brainstorming-session-2026-11-22-0014.md (added by user during discovery)

## Validation Findings

### Format Detection

**PRD Structure (Level-2 headers, in order):**
1. Executive Summary
2. Success Criteria
3. Product Scope
4. User Journeys
5. Domain Requirements
6. Innovation Analysis
7. Project-Type Requirements (Web App)
8. Functional Requirements
9. Non-Functional Requirements

**Frontmatter:** `projectType: Web App`, `domain: Legal publishing / bookselling (Arabic-first, Morocco)`, `status: draft-for-review`. Flat metadata keys (no nested `classification.domain` / `classification.projectType` block) — functionally equivalent, noted for consistency.

**BMAD Core Sections Present:**
- Executive Summary: Present
- Success Criteria: Present
- Product Scope: Present
- User Journeys: Present
- Functional Requirements: Present
- Non-Functional Requirements: Present

**Conditional sections:** Domain Requirements (Present), Innovation Analysis (Present), Project-Type Requirements (Present) — all three present; the PRD carries the complete 9-section BMAD structure.

**Format Classification:** BMAD Standard
**Core Sections Present:** 6/6

### Information Density Validation

**Anti-Pattern Violations:**

**Conversational Filler:** 0 occurrences
- "The system will allow users to..." — 0; "It is important to note that..." — 0; "In order to" — 0; "For the purpose of" — 0; "With regard to" — 0

**Wordy Phrases:** 0 occurrences
- "Due to the fact that" — 0; "In the event of" — 0; "At this point in time" — 0; "In a manner that" — 0

**Redundant Phrases:** 0 occurrences
- "Future plans" — 0; "Past history" — 0; "Absolutely essential" — 0; "Completely finish" — 0

**Total Violations:** 0

**Severity Assessment:** Pass

**Near-variant notes (not counted):** None of the listed patterns have near-variants in the file. Word-adjacency checks were benign and excluded by design: line 105 "Chat history as the ledger" is legitimate domain language; NFR-12 (line 224) "shall enable a trained staff member to..." and NFR-17 (line 229) "shall let staff delete..." sit inside the required "The system shall [metric] [condition] [measurement method]" NFR template with concrete metrics — not filler. All 18 NFRs conform to the required template; FR tables use correct "Users can… / staff can…" capability phrasing.

**Recommendation:** PRD demonstrates good information density with minimal violations — prose sections are declarative and information-packed; FR/NFR tables carry capability + acceptance criteria + trace with no filler.

### Product Brief Coverage

**Product Brief:** product-brief-dalfk-ng-2026-11-22.md

#### Coverage Map

**Vision Statement:** Fully Covered
~90% market position, 2019-era static catalog, mobile/RTL-first order-request platform without payment/accounts, one ledger closed by phone/WhatsApp, edition-trust moat + WhatsApp connective tissue + Arabic dignity positioning, three named releases, single-droplet stack → §1 (PRD L15), §3 incl. "Beyond (2–3 years)" (L38–71), §7 stack constraints (L134–141). Note: the brief's "why now" urgency (Django 2.0/jQuery EOL, closing migration window) has no PRD counterpart — Informational Gap #5.

**Target Users:** Fully Covered
All six brief personas map to PRD journeys: Youssef → J-1; Maître Benkirane → J-2; Haj Larbi → J-3 ("no reseller account by design"); shop team (boss, Chafika, Mohcine) → J-4/J-5/J-9; professors/trainee authors → J-6; Gulf buyer → J-7. PRD adds J-8 practitioner (enrichment, matches brief's long-term usage note). Gap: "librarians" (Brief L25 audience enumeration) absent from every PRD persona and §1 target-user list — Informational Gap #1 (brief never develops them into a persona; likely intentional compression).

**Problem Statement:** Fully Covered
All four problem areas (passive vitrine; on-page trust questions unanswered; 2019 look/loads on phones; ceremony-heavy back-office + nephew dependence) and all five impact bullets (lost orders; eroded trust; SEO at risk; buried moat; invisible revenue lines) are covered across §1, §6 Innovation Analysis rows, FR-2/3/4, DR-1/DR-6, SC-1–SC-5, SC-10, SC-12. All four "why existing solutions fall short" bullets → §6 comparison columns.

**Key Features:** Fully Covered
All 9 MVP features (§3 R1 #1–9 + FR-1–FR-16); all 8 R2 deferred items (§3 R2 + FR-17–FR-25, same release assignment); all 6 R3 deferred items (§3 R3 + FR-26–FR-31, same release assignment). Gap: "SQLite FTS5" engine name from the brief appears only as "exact-match full-text search acceptable for v1" (§7 L139) — Informational Gap #4 (correctly de-specified for a PRD, arguably).

**Goals/Objectives:** Fully Covered
All 5 business objectives → SC-2, SC-8/SC-9/SC-10, SC-4/NFR-13, SC-12, SC-5/SC-11. All 12 KPI rows → SC-1…SC-11 one-to-one with matching targets. Two user-success signals partially covered: "catalog links circulating in class-group chats" exists only as a J-1 journey step, never a measured signal (Informational Gap #2); bookshop "what's-new visits trigger phone orders" has no SC, and FR-12's trace cites a non-existent "SC (bookshop)" (Informational Gap #7 — trace-hygiene defect).

**Differentiators:** Fully Covered
Edition trust moat → §6 + FR-2/3/8/12 + DR-6; WhatsApp-native account-free orders → §6 + novel #2 + FR-17–19/23; Filigrane Fortress → DR-1 + FR-29 + NFR-8 + §6 content-moat row (market-uniqueness claim "Morocco's only free Arabic legal content" never asserted in PRD — Informational Gap #6); self-running catalog / Zero-Nephew / trust-as-permission → SC-4, NFR-13, novel #1/#3, FR-13; Modern Arabic Dignity → §6 Look row + DR-5 + NFR-18 + §7 platform (360×640 + desktop matrix).

**Constraints:** Fully Covered
All 6 firm rejections (no payment, no reseller machinery, no customer accounts, no RBAC/≤2 logins, no carrier picker, no AI-rewritten text) → §3 out-of-scope list + DR-2/DR-3/DR-4 + FR-13 + NFR-17. Stack, media pipeline, search v1, notifications, daily backups + one-command restore, three-person non-technical team → §7 (L136–141) + NFR-7/NFR-8/NFR-10/NFR-11. Gap: shop-team hat assignments (Chafika/Mohcine role detail, Brief L86) absent — Informational Gap #3.

#### Coverage with Divergence (no contradictions; benign, worth reviewer confirmation)

| # | Brief | PRD | Nature |
|---|------|-----|--------|
| D1 | Ledger adoption KPI qualitative: "Regular use = ledger is the single truth" | SC-9 quantifies: ≥ 90% same-working-day entry; weekly source-field audit | Qualitative → quantitative tightening |
| D2 | Edition Archive: differentiator #1, **no release assigned** | Formally assigned **R1** (FR-8, DR-6, J-2) — yet absent from the PRD's own §3 R1 feature list (L40–48) | Release assignment added + PRD-internal list inconsistency |
| D3 | Social flywheel "near-zero manual effort" | FR-27: "≤ 1 minute of staff effort; zero developer steps" | Quantified |
| D4 | Lighthouse ≥ 90 blanket at launch | SC-1/NFR-1 scoped to home, catalog, 10 most-visited book pages (NFR-2/-3 add page-weight/LCP budgets to all templates) | Metric scope narrowed |
| D5 | Web-orders trend "by end of Release 2" (text) vs "from launch" (KPI table) | SC-8: "rising trend from R2 launch" | Timeframe clarified |

#### Coverage Summary

**Overall Coverage:** Very high — effectively complete. Every brief persona, problem area, MVP/R2/R3 feature, business objective, KPI row, differentiator, and firm rejection has a verifiable PRD counterpart with matching release assignments; the PRD adds rigor the brief lacks (SC-6, DR-1–DR-6, NFR-6/-7/-9/-14/-15/-16).
**Critical Gaps:** 0
**Moderate Gaps:** 0
**Informational Gaps:** 7 — (1) librarians absent from PRD personas; (2) class-group-chat circulation never a measured signal; (3) shop-team hat detail absent; (4) "SQLite FTS5" engine name dropped; (5) "why now" urgency rationale absent; (6) market-uniqueness claim for the corpus never asserted; (7) FR-12 trace cites non-existent "SC (bookshop)" — no SC measures bookshop-persona success.

**Shared ambiguity (both docs):** the "what's-new shelf" is referenced by both (Brief L98/L118; PRD J-3 L81, FR-31 L205) but defined by no FR in either document — FR-26 is the personalized "since *your* last visit" variant, not the public shelf. Related: FR-31 traces to SC-11 "(Meta ads alignment)" but SC-11's text measures no ad-campaign landings. Worth resolving in PRD revision.

**Recommendation:** PRD provides good coverage of Product Brief content. No revision required for coverage; the informational gaps and the what's-new-shelf ambiguity are candidates for a light editorial pass.

### Measurability Validation

#### Functional Requirements

**Total FRs Analyzed:** 31

**Format Violations:** 18 — one systemic root cause across three tables
FR-1–FR-13 are compliant: their table headers carry the actor (L153 `Capability (users can…)`, L166 `Capability (staff can…)`). The Migration, R2, and R3 tables dropped the convention — plain `| ID | Capability |` headers (L176, L184, L198) with no actor in any capability statement:
- Migration table (L176): FR-14 (L178), FR-15 (L179), FR-16 (L180) — e.g., "Migrate catalog data: books as unique editions…" — who migrates? Undefined.
- R2 Orders table (L184): FR-17–FR-25 (L186–194) — e.g., "Use a cart without an account…", "Hear every order…" — user-vs-staff only inferable via journey traces.
- R3 Moat table (L198): FR-26–FR-31 (L200–205) — e.g., "Land ad campaigns on the what's-new shelf…" — staff? marketer? Undefined.
- Worst case FR-23 (L192): "Recognize returning customers by phone number" — genuinely ambiguous: does the *system* recognize or does *staff*?
- FR-19 (L188) and FR-27 (L201) partially recover the actor in acceptance criteria — still counted; the capability statement itself lacks it. Remediation is cheap: three table-header edits or per-FR actor prefixes.

**Subjective Adjectives Found:** 1
- FR-29 (L203): "queries return relevant page hits" — "relevant" is subjective with no metric in the FR (no precision/recall target, no gold-query set).
- Borderline, not counted (operationalized by concrete ACs): FR-7 "unfurl cleanly" (L161), FR-8 "clearly marked non-current" (L162). Weak-criterion note, uncounted: FR-6 "empty state offers guidance" (L160) — "guidance" unspecified.

**Vague Quantifiers Found:** 0 — grep for multiple/several/some/many/few/various returns zero matches; FRs use precise quantifiers (≤ 24/page, 50 most-visited titles, 100%, 0 404/410, ≥ 1 post, ≤ 30 seconds).

**Implementation Leakage:** 0 — no technology/library/stack names in FR text. Borderline terms reviewed and judged capability/measurement-relevant: "authors (M2M)" (FR-14, data-model fact), "Scanner Bridge"/"server-side" (FR-10, feature name + security-relevant behavior), "JS disabled"/"OG tags"/"301"/"Search Console"/"raw OCR text" (test conditions and measurement mechanisms).

**FR Violations Total:** 19 findings across 18 distinct FRs (18 format + 1 subjective; FR-29 double-affected)

#### Non-Functional Requirements

**Total NFRs Analyzed:** 18

**Missing Metrics:** 0 — every NFR carries a concrete criterion (scores, ms, MB, s, %, counts, device matrices).

**Incomplete Template:** 1
- NFR-10 (L222): "accept only validated image/PDF uploads (type and size limits)" — limits *named* but never *stated*: no numeric size limit, no enumerated allowed types. Measurement method present, but a tester must invent the enforced threshold.
- Observation, not counted: NFR-2 (L214) claims "any public page" but measures "the 10 most-visited book pages" — stated condition broader than measured condition.

**Missing Context:** 14 — metric+condition+measurement complete but no why/who note (NFR-6-style parenthetical absent): NFR-1 (213), NFR-2 (214), NFR-3 (215), NFR-4 (216), NFR-5 (217), NFR-7 (219), NFR-8 (220), NFR-9 (221), NFR-10 (222), NFR-11 (223), NFR-14 (226), NFR-15 (227), NFR-16 (228), NFR-18 (230). Context present in 4: NFR-6 (L218, the model: "target reflects the deliberate single-droplet deployment"), NFR-12 (L224, names actor), NFR-13 (L225, names beneficiary + scope), NFR-17 (L229, rationale parenthetical + actor). Under a stricter bar (explicit why-note required, not just embedded beneficiary) the count rises to 17 — severity unchanged.

**NFR Violations Total:** 15 findings across 14 distinct NFRs (1 incomplete template + 14 missing context; NFR-10 double-affected)

#### Overall Assessment

**Total Requirements:** 49 (31 FR + 18 NFR)
**Total Violations:** 34 findings, affecting 32 distinct requirements

**Severity:** Critical (>10) — robust to counting method: even excluding the systemic actor defect entirely, hard defects alone (FR-29 "relevant" + NFR-10 unstated limits + 14 missing-context) total 16 → still Critical.

**Recommendation:** Many requirements are not measurable or testable. Requirements must be revised to be testable for downstream work.

**Character note for the revision:** the PRD's measurability is genuinely strong — quantifiers, vague quantifiers, and leakage are essentially clean, and every NFR has a measurement method. The Critical rating is driven by two systemic, cheaply-fixable patterns: (1) the actor convention silently dropped from three of five FR tables; (2) NFR context notes present only in NFR-6/12/13/17. No single FR/NFR is qualitatively weak except FR-29's "relevant" and NFR-10's unstated upload limits.

**Exemplary requirements:** FR-2 (field-by-field check, 50 titles, 360×640), FR-4 (≤ 2 taps + watermark check + median ≤ 5 MB), FR-9 ("zero orphan fields" + timed end-to-end), FR-16 (100% 301, 0 404/410, 0 chains + Search Console check), FR-21 (three channels within 60 s over 10 orders); NFR-6 (the context-note model every other NFR should imitate), NFR-12, NFR-13, NFR-16.

### Traceability Validation

#### Chain Validation

**Executive Summary → Success Criteria:** Intact
Every SC-1…SC-12 has a basis in the exec summary's vision/differentiators/target users/release descriptions (L15). Non-blocking observations: the first-listed differentiator — edition trust ("Edition Passport + Edition Archive") — has no dedicated SC; its outcome measure lives only in J-2's success signal ("customers calling to ask which edition is current — falls toward zero", L80). SC-11's stand-QR and SC-12's Publish-With-Us components trace to §3 scope (L58) and the target-user list rather than L15's release descriptions — partial basis, not a break.

**Success Criteria → User Journeys:** Intact
All 12 SCs supported by ≥ 1 journey: SC-1←J-1; SC-2←J-9; SC-3/4/5←J-4; SC-6←J-9; SC-7/9/10←J-5; SC-8←J-3; SC-11←J-8 (+J-4 social-post step); SC-12←J-6, J-7. Nuance: SC-11's stand-QR component has no journey at all.

**User Journeys → Functional Requirements:** Gaps Identified
All 36 FR IDs cited in "Maps to" columns resolve and listed FRs enable their journeys, with these exceptions:
1. **J-3 "what's-new" surface gap (L81):** J-3's first step is "Opens category / what's-new" at R1/R2, but no R1/R2 FR defines a what's-new listing — only FR-26 (L200, R3, personalized) and FR-31's "what's-new shelf" (L205, R3). §3 places "what's new since you last looked" explicitly in R3 (L58). Either J-3's R1/R2 flow shouldn't include what's-new, or an R1/R2 FR is missing. FR-26 traces to J-3 while J-3 doesn't list it — release-phase mismatch.
2. **Reverse-trace mismatches (FR claims a journey that doesn't list it):** FR-6→J-2 (L160 vs L80; J-2 has no search step — though J-1 lists FR-6, its flow has no search step either); FR-13→J-4/J-5 (enabler FR, unlisted); FR-18→J-5 (web-order arrival depends on it, unlisted); FR-26→J-3.
3. Minor: J-3 "follows successor links" uses FR-3's capability but doesn't list FR-3; J-3's R1 phone-order step has no FR defining that surface (only FR-2's "order path" field).

**Scope → FR Alignment:** Intact
R1 items 1–9 all supported (item 1→FR-1/2 + NFR-1/2/3/16/18; item 2→FR-2/3/12; item 3→FR-4; item 4→FR-5; item 5→FR-7; item 6→FR-6; item 7→FR-9/10/11; item 8→FR-14/15; item 9→FR-16). Every R2 scope element → FR-17–25; every R3 element → FR-26–31. No FR is fully homeless; three soft homes: FR-1 (loosely under item 1), FR-8 Edition Archive (grounded in exec-summary differentiator + DR-6, absent from items 1–9 — confirms Divergence D2), FR-13 (grounded in the out-of-scope RBAC rejection + §7 rather than a positive item).

#### Orphan Elements

**Orphan Functional Requirements:** 0 — no FR lacks both a journey and a business-objective trace (31/31 verified).

**Journey-orphaned FRs (partial orphans):** 2
- FR-28 (L202): SC-11 only — no journey lists or traces it (stand-QR posters have no persona journey).
- FR-31 (L205): SC-11 only — no journey covers Meta-ad landing.

**Unsupported Success Criteria:** 0 — 12/12 covered.

**User Journeys Without FRs:** 0 — 9/9 resolve; J-3 carries one flow step without an FR (the what's-new gap above).

#### Dangling / Non-existent ID Citations

- **FR-12 Trace: "SC (bookshop)" (L171)** — not a valid SC ID; unresolvable citation. (FR-12 itself is not an orphan: J-3 lists it, and J-4 does too.)
- All other FR Trace citations resolve: J-1…J-9 ✓, SC-1…SC-12 ✓, DR-1/DR-6 ✓, NFR-5/NFR-11 ✓; all journey "Maps to" IDs resolve ✓; DR-1 sub-traces and acceptance-criteria cross-refs resolve ✓.
- **Loose trace (not dangling):** FR-31 cites "SC-11 (Meta ads alignment)" (L205), but SC-11's text (L33) measures no ad-campaign landings — FR-31's real grounding is §3 R3 (L58).

#### Traceability Matrix (summary, grouped by trace pattern)

| Group | FRs | Journey trace | SC / other trace |
|---|---|---|---|
| A — J + SC (12) | FR-1, FR-2, FR-9, FR-11, FR-14, FR-16, FR-18, FR-20, FR-25, FR-27, FR-29, FR-30 | each ≥ 1 J | each ≥ 1 SC (FR-29 also DR-1) |
| B — J + multiple SC (3) | FR-10, FR-15, FR-19 | J-4 / J-9 / J-5 | SC-5+DR-1 / SC-5,SC-6 / SC-9,SC-10 |
| C — J + DR/NFR, no SC (4) | FR-4, FR-6, FR-8, FR-21 | J-1 / J-2* / J-2 / J-5 | DR-1 / NFR-5 / DR-6 / NFR-11 |
| D — J only (9) | FR-3, FR-5, FR-7, FR-13, FR-17, FR-22, FR-23, FR-24, FR-26 | each ≥ 1 J | — |
| E — J + dangling SC (1) | FR-12 | J-3 (also J-4) | "SC (bookshop)" — invalid |
| F — SC only, no J (2) | FR-28, FR-31 | — | SC-11 (solid / loose) |

\* = not reciprocated in that journey's "Maps to". Coverage: FRs with ≥ 1 journey trace 29/31; FRs with ≥ 1 valid SC trace 17/31; FRs with neither 0/31; SCs journey-supported 12/12; journeys flow-consistent 8/9.

**Total Traceability Issues:** 9 (5 substantive: J-3 what's-new gap; FR-12 dangling "SC (bookshop)"; FR-28 journey-orphaned; FR-31 journey-orphaned; FR-31→SC-11 loose trace. 4 consistency: FR-6/FR-13/FR-18/FR-26 reverse-trace mismatches.) Informational, not tallied: edition-trust differentiator has no dedicated SC; DR-2…DR-5 never cited by any FR Trace column (substance covered by NFR-17/NFR-18 and FR acceptance criteria instead).

**Severity:** Warning — no true orphan FRs (0/31, so not Critical), but one broken chain (Journeys→FRs), one dangling citation, and two journey-orphaned FRs require fixes before implementation.

**Recommendation:** Traceability gaps identified — strengthen chains to ensure all requirements are justified. Concretely: define (or de-scope from J-3's R1/R2 step) the what's-new surface; fix FR-12's trace to a real SC (or add a bookshop-success SC); give FR-28/FR-31 a journey home or accept them as objective-only; and reciprocate FR-6/13/18/26 in the journeys' Maps-to lists.

### Implementation Leakage Validation

Scope: §8 (FR-1…FR-31) and §9 (NFR-1…NFR-18). Systematic term-category grep plus full-context read of every FR/NFR row. Every technology-adjacent term found was individually judged for capability relevance.

#### Leakage by Category

**Frontend Frameworks:** 0 — no framework named in any FR/NFR (React appears only in §7 L136).
**Backend Frameworks:** 0 — FastAPI confined to §7 L136.
**Databases:** 0 — generic "database" (NFR-7/17); "SQL dump" (FR-14, L178) describes the legacy source data; "M2M" (L178) is a data-model fact; SQLite only in §7.
**Cloud Platforms / Infrastructure:** 0 — no hosting named; NFR-6's "single-droplet" parenthetical (L218) is non-normative rationale, documented as borderline below.
**Libraries:** 0 — no watermarking, OCR, search, or analytics tool specified anywhere in §8–9 (Tesseract absent from the document).
**Data Formats:** 0 — PDF = the deliverable public artifact (DR-1); OG tags = unfurl-metadata standard; QR = print-to-web encoding standard; HTML/CSS/JS = page-weight budget constituents; JSON/XML/YAML/CSV absent.
**Architecture Patterns:** 0 — "prerendered" (NFR-4/NFR-16) expresses the SEO/no-JS business requirement with implementation-neutral measurement; the actual prerender/SSR decision lives in §7, which treats it as an equivalence class.
**Protocols:** 0 — HTTPS/TLS (NFR-9) = security outcome spec; 301/404/410 (FR-16) = observable redirect semantics; no REST/GraphQL/WebSockets; notably no URL schemes named (FR-22 says "intents open the correct app", not `tel:`/`wa:`).
**Other Implementation Details:** 0 — no algorithms, storage choices, or hosting prescribed.

#### Terms reviewed and cleared (capability-relevant, with reasoning)

JS disabled (FR-1, NFR-16 — test condition) · PDF (FR-4/15/29, NFR-7/10 — the deliverable artifact format per DR-1) · WhatsApp (FR-5/7/18/19/21/22/25/30, NFR-11 — business channel, no SDK/API prescribed) · Android/iOS/360×640/tablet (FR-2/5/7/17/21/22, NFR-11/15 — observable compatibility targets) · OG tags/cards (FR-7, FR-25) · Scanner Bridge (FR-10 — internal feature name) · server-side (FR-10, NFR-10 — security-outcome spec: watermark/strip on trusted infrastructure before publication) · SQL dump (FR-14 — migration source fact) · 301/404/410 + Search Console (FR-16 — redirect semantics + measurement instrument) · intents (FR-22 — observable device behavior) · QR (FR-28 — product artifact) · OCR + network inspection (FR-29 — domain capability + measurement method, no engine named) · Lighthouse CI (NFR-1/3), network capture/cold cache (NFR-2), load test (NFR-4/5), no-JS crawl (NFR-16), database inspection (NFR-17) — measurement methods · largest contentful paint / simulated throttling (NFR-3 — standard web-vitals metric) · HTTPS/TLS/auto-renewed certificates (NFR-9 — security outcome, no tooling named) · WCAG 2.1 AA (NFR-14 — compliance standard) · browser/OS matrix (NFR-15 — compatibility targets) · Meta ads (FR-31 trace — marketing channel) · email (FR-21, NFR-11 — channel) · bank transfer (FR-25 — business payment path) · analytics (FR-25/30/31 — generic, no vendor named).

**Borderline items, both judged capability-relevant (not counted):**
- NFR-6 (L218): "single-droplet deployment" parenthetical — non-normative calibration of the 99.5% target against the already-binding single-server constraint (DR-3, §7); suggests neutral wording "single-server deployment" in a future edit.
- NFR-4/NFR-16 (L216/L228): "prerendered" — the binding business requirement is complete HTML without client JS (SEO moat, SC-2); measurement criteria are implementation-neutral.

#### Summary

**Total Implementation Leakage Violations:** 0

**Severity:** Pass

**Recommendation:** No significant implementation leakage found. Requirements properly specify WHAT without HOW. §8's own preamble ("Each FR states a capability (not an implementation)") holds up under inspection.

**Note:** Capability-relevant terms (measurement instruments, standards, business channels, deliverable formats) are acceptable when they describe WHAT the system must do — verified for every term above. 

**Informational note (outside §8–9 scope):** stack names live in §7 (L134–141: "Prerendered/SSR React + FastAPI + SQLite on a single cheap DigitalOcean droplet", L136), which the PRD itself frames under "binding decisions from the brief; the architecture doc will detail" (L134) — inherited constraints for the architecture document, not requirements leakage. "Django 2.0" (§6 L107) describes the incumbent site in the competitive table, not the target build.

### Domain Compliance Validation

**Domain:** Legal publishing / bookselling (Arabic-first, Morocco)
**Complexity:** LegalTech-signaled; publishing/e-commerce substance — validated under the publishing + Moroccan e-commerce regulatory regime

**Classification analysis:** The CSV's legaltech signals match lexically (legal, law, attorney appear throughout) but describe the merchandise's subject matter and buyer personas, not the software's function — `court` appears exactly once in the entire PRD (inside §5's own exclusion sentence, L91); litigation/patent/contract never appear; the attorney (J-2, J-8) is a buyer, not an operating user role. The legaltech key concerns (bar ethics, attorney-client privilege, court integration) presuppose legal-practice software, which this storefront is not. §5's self-classification (L91) is sound: signals present, legal-practice substance absent (grep-verified across FR-1…FR-31). The regime that DOES apply — publishing and Moroccan e-commerce obligations — is substituted via DR-1…DR-6 and validated below. One soft spot: legaltech's "data retention" concern, implicitly dismissed with the row, legitimately re-enters via Law 09-08 and is under-specified there.

#### Required Special Sections (applicable regime)

**Copyright/IP protection:** Present, Adequate — full chain with measurable checks at every stage: ingest (FR-10 L169, FR-15 L179), storage (NFR-10 L222), publication (FR-4 L158, NFR-8 L220), search-inside (FR-29 L203 "network inspection… shows no raw OCR text"), ongoing (SC-5 L27); AI-rewrite hole closed by DR-2 (L94) + firm rejection (L67). Minor note: distribution-rights verification for "Distribué pour [X]" titles (L41, L156) unaddressed.

**Personal data (Morocco Law 09-08 / CNDP):** Present, PARTIALLY adequate — minimization and deletion concretely covered (DR-3 L95; NFR-17 L229 with DB-inspection deletion test; FR-18 L187 field-set enforcement; no accounts L64/L75). Genuinely absent (grep-verified `retention` = 0 matches): retention duration for order data; access/rectification rights (09-08 grants both — PRD covers only deletion); CNDP prior-declaration formality ("CNDP" appears only as a regime label, L95 — no owner, no timing); deletion's backup scope (NFR-17 verifies live-DB deletion but NFR-7's daily backups L219 would still contain deleted customers' data — unaddressed).

**Distance selling (Law 31-08 consumer protection):** Present, Adequate — DR-4 (L96) states the no-automatic-commitment duty; concretely realized via ledger-entry checkout (FR-18 L187), staff-tap-only progression (FR-20 L189), honest stock (FR-12 L171), same-day-contact KPI (SC-7 L29), payment rejection (L62). Minor: the "we confirm by phone/WhatsApp" framing copy lives only in DR-4 with no FR-level acceptance trace; price display never addressed (`price` appears only in the out-of-scope wholesale-mirrors line L63; FR-2's above-the-fold field list L156 omits price — coherent if the model is quote-by-phone, but the PRD never says so).

**Arabic-language duty:** Present, Adequate — DR-5 (L97) + NFR-18 (L230, native-speaker review) + L145 (`lang="ar" dir="rtl"`) + FR-11 (L170) + NFR-14 (L226).

**Edition truth / editorial responsibility:** Present, Adequate — strongest-covered requirement: DR-6 (L98), DR-2 (L94), FR-2/FR-3/FR-8/FR-9/FR-12 with the direct acceptance test "no superseded edition is presented as current" (L162) and acyclic-graph enforcement (L157); J-2 (L80) behavioral signal.

**Payment-scope avoidance (no PCI-DSS):** Present, Adequate, explicitly reasoned — DR-4 (L96 "no online payment means no PCI-DSS scope"), L62, NFR-17 storage-scope verification, FR-25 keeps even GCC payment off-platform.

**Legaltech exclusions — verified, no contradiction:** §5 (L91) explicitly excludes attorney-client privilege, court integration, bar regulation with rationale; practitioner legal ethics covered by the same rationale (PRD's own ethics are editorial: DR-2, DR-6). Contradiction sweep clean: `court` only in the exclusion sentence; `client` matches are browser terms ("Client-side cart" L54, "client JS" L128); no FR or journey implies legal-practice function.

#### Compliance Matrix

| Requirement | Status | PRD evidence | Notes |
|-------------|--------|--------------|-------|
| Copyright/IP protection | Met | DR-1; FR-4, FR-10, FR-15, FR-29; NFR-8, NFR-10; SC-5; DR-2; L67 | Full chain, measurable at every stage; distribution-rights nuance unaddressed |
| Personal data 09-08/CNDP | **Partial** | DR-3; NFR-17; FR-18; L64, L75 | Minimization + deletion covered; retention duration, access/rectification, CNDP formality, deletion-vs-backups all absent |
| Distance selling 31-08 | Met | DR-4; FR-12, FR-18, FR-20; SC-7; J-5; L62 | Confirmation copy untraced to FR; price-display decision unrecorded |
| Arabic-language duty | Met | DR-5; NFR-18; L145; FR-11; NFR-14 | Obligation + mechanism + measurable check |
| Edition truth / editorial responsibility | Met | DR-6; FR-2, FR-3, FR-8, FR-9, FR-12; DR-2; J-2 | Direct acceptance test + acyclic enforcement; strongest section |
| Payment-scope avoidance | Met | DR-4; L62; NFR-17; FR-25 | Explicitly reasoned; verified by DB inspection |
| Legal ethics (practitioner) | Justifiably excluded | §5 L91 | PRD's ethics are editorial (DR-2, DR-6) |
| Bar regulations | Justifiably excluded | §5 L91 | Attorney persona is a buyer |
| Attorney-client privilege | Justifiably excluded | §5 L91; DR-3 | Only personal data is purchaser contact data |
| Court system integration | Justifiably excluded | §5 L91 | No FR integrates with any court system |

#### Summary

**Required Sections Present:** 6/6 applicable obligations have a corresponding section (one Partial: Law 09-08)
**Compliance Gaps:** 4 substantive (all in the 09-08 row: retention duration, access/rectification rights, CNDP prior-declaration formality, deletion-vs-backup scope) + 2 minor notes (31-08 confirmation copy untraced; price-display decision unrecorded)

**Severity:** Warning — no applicable regulatory section is missing entirely (DR-3 names the regime), so not Critical; but the 09-08 obligation is materially incomplete.

**Recommendation:** Some domain compliance sections are incomplete. Strengthen documentation for full compliance. Concretely, before sign-off extend DR-3/NFR-17 with: (1) a retention duration or explicit retention-policy decision for order data; (2) access/rectification via the same staff-action path as deletion; (3) a named owner and timing for the CNDP prior declaration (organizational, but the PRD claims the regime and should acknowledge the formality); (4) extend the NFR-17 deletion test to state backup handling. Optionally: trace the "we confirm by phone/WhatsApp" copy to an FR acceptance criterion, and record the price-display decision (quote-by-phone vs. shown price).

**Self-classification verdict:** §5's reasoning holds up under grep-verification; the one under-specified obligation is Law 09-08, where legaltech's dismissed "data retention" concern legitimately re-enters.

### Project-Type Compliance Validation

**Project Type:** Web App (frontmatter L6) — matches CSV row `web_app`. Detection signals fit: browser matrix, mobile-first stance, dedicated SEO block, "the public site and the admin are the only surfaces" (L124). SPA/MPA stance explicitly stated: prerendered/SSR, not a SPA (L40, L128, L136; FR-1 "full content with JS disabled"; NFR-16 no-JS crawl).

#### Required Sections

**browser_matrix:** Present — L123 (Chrome/Safari on Android 6+/iOS 12+; latest two versions of Chrome, Firefox, Safari, Edge on desktop) + NFR-15 (L227: same matrix + manual pass on 3 reference devices before each release). Answers "Browser support?" fully: named browsers, minimum versions, verification method with reference hardware.

**responsive_design:** Present — L122 (mobile-first; primary reference viewport 360×640; fully functional on weak 3G) + FR-2 (L156 above-the-fold check at 360×640) + FR-17 (L186, works on 2016-era Android) + J-1 (L79). Concrete viewport and network constraints, not a vague "responsive" one-liner.

**performance_targets:** Present — NFR-1 (Lighthouse ≥ 90, CI weekly), NFR-2 (≤ 1 MB compressed first view), NFR-3 (LCP ≤ 2.5 s), NFR-4 (p95 ≤ 200 ms @ 100 users), NFR-5 (search p95 ≤ 1 s), supported by SC-1. Quantified budgets with metric + condition + measurement method across pages, payload, search, and server.

**seo_strategy:** Present — §7 SEO block L126–132 (prerendered/SSR all public routes; unique Arabic titles/meta + OG/Twitter cards; single-hop 301 map + XML sitemap + canonicals; structured data for edition-aware SERP; Search Console baseline vs SC-2 monthly) + FR-16 + SC-2 + NFR-16. The heading itself names SEO "the moat's substrate" — preservation, indexing, social unfurls, and measurement all covered.

**accessibility_level:** Present — L145 (WCAG 2.1 AA on all public pages; `lang="ar" dir="rtl"`; keyboard navigable; Arabic screen-reader labels; contrast) + NFR-14 (L226: zero critical automated-scan violations per release + manual keyboard/Arabic screen-reader pass reaching admin ledger pages too). Level and scope both defined.

#### Excluded Sections (Should Not Be Present)

**native_features:** Absent ✓ — explicit rejection at L124 ("No native apps, no CLI"). Full-text scan clean: "WhatsApp-native" = messaging channel; "native-speaker review" = language QA; parrot notifications = shop-side tablet sound, not customer-device push; FR-10 camera capture is an admin web flow with no device-permission or app-store requirement.

**cli_commands:** Absent ✓ — explicit rejection at L124. Transparency note: L141's backup "restore is a documented one-command operation the owner can run" is an ops runbook statement in deployment constraints, not a CLI section — not a violation, but worth carrying into the architecture doc (define how it's surfaced to the non-technical owner: admin button vs. shell script — the sole spot where a CLI-shaped obligation could re-enter).

#### Compliance Summary

**Required Sections:** 5/5 present
**Excluded Sections Present:** 0 (target 0)
**Compliance Score:** 100%
**Implicit key questions answered:** SPA/MPA → prerendered/SSR (L40, L128, L136); Browser support → L123/NFR-15; SEO → clearly yes (L126–132); Real-time → bounded to order notifications ≤ 60 s (NFR-11), no real-time product surface claimed; Accessibility → WCAG 2.1 AA (L145, L226).

**Severity:** Pass

**Recommendation:** All required sections for web_app are present. No excluded sections found. No remediation required; carry the one-command-restore surfacing question into the architecture doc.

### SMART Requirements Validation

**Total Functional Requirements:** 31 (capability + acceptance criteria scored together)

#### Scoring Summary

**All scores ≥ 3:** 100% (31/31)
**All scores ≥ 4:** 77.4% (24/31 — sub-4 cohort: FR-6, FR-12, FR-13, FR-26, FR-28, FR-29, FR-31)
**Overall Average Score:** 4.8/5.0

#### Scoring Table

| FR # | Specific | Measurable | Attainable | Relevant | Traceable | Average | Flag |
|------|----------|------------|------------|----------|-----------|---------|------|
| FR-1 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-2 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-3 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-4 | 5 | 5 | 5 | 5 | 4 | 4.8 | |
| FR-5 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-6 | 4 | 3 | 5 | 5 | 3 | 4.0 | |
| FR-7 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-8 | 4 | 4 | 5 | 5 | 5 | 4.6 | |
| FR-9 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-10 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-11 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-12 | 5 | 5 | 5 | 5 | 3 | 4.6 | |
| FR-13 | 5 | 4 | 5 | 5 | 3 | 4.4 | |
| FR-14 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-15 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-16 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-17 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-18 | 5 | 5 | 5 | 5 | 4 | 4.8 | |
| FR-19 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-20 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-21 | 5 | 5 | 4 | 5 | 5 | 4.8 | |
| FR-22 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-23 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-24 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-25 | 5 | 5 | 5 | 5 | 5 | 5.0 | |
| FR-26 | 4 | 4 | 5 | 5 | 3 | 4.2 | |
| FR-27 | 4 | 5 | 5 | 5 | 5 | 4.8 | |
| FR-28 | 5 | 5 | 5 | 5 | 3 | 4.6 | |
| FR-29 | 4 | 3 | 4 | 5 | 5 | 4.2 | |
| FR-30 | 5 | 4 | 5 | 5 | 5 | 4.8 | |
| FR-31 | 3 | 4 | 5 | 4 | 3 | 3.8 | |

**Legend:** 1=Poor, 3=Acceptable, 5=Excellent. **Flag:** X = score < 3 in one or more categories — none flagged.

#### Improvement Suggestions

**Flagged FRs (any criterion < 3):** None — the known defects all land at the "3" anchors (partially traceable / partially measurable), not below. The weak-point watch list instead:

**Traceability (six FRs at T=3 — the PRD's weakest dimension):**
- **FR-12 (L171):** phantom "SC (bookshop)" citation. Fix: cite J-3 alone, or close the real gap — no SC measures stock honesty despite it being a stated differentiator (L108) and J-3's success signal; add a bookshop-success SC.
- **FR-28 (L202):** SC-11 only, no journey. Fix: add a stand-discovery step to J-3 or a short event-visitor journey.
- **FR-31 (L205):** "SC-11 (Meta ads alignment)" stretches the citation — SC-11 (L33) says nothing about ads; no journey maps to it. Fix: extend SC-11 or add SC-13 ("per-campaign clicks reported separately") and tie FR-31 to J-3's what's-new step.
- **FR-13 (L172):** cites J-4/J-5, unreciprocated, no SC. Fix: cite SC-4 (the two-login/no-RBAC decision IS the Zero-Nephew access story) and/or add to J-4's Maps-to.
- **FR-26 (L200):** cites J-3, unreciprocated, no SC. Fix: add FR-26 to J-3's Maps-to (its natural home is J-3's "opens category / what's-new" step).
- **FR-6 (L160):** cites J-2 but J-2 doesn't list it; J-1 lists it but FR-6 doesn't cite J-1 — crossed wires; neither journey actually describes a search step. Fix: correct the trace to J-1 and add an explicit search step.

**Measurability (two FRs at M=3):**
- **FR-29 (L203):** "queries return relevant page hits" — subjective. Fix: pilot exit criterion, e.g., "on a fixed 20-query Arabic test set over the 50 pilot books, the expected page hit appears in top-3 results for ≥ 80% of queries."
- **FR-6 (L160):** "empty state offers guidance" — unfalsifiable as written. Fix: enumerate the guidance (echo query, 3 category links, browse CTA).

**Specificity (one FR at S=3):**
- **FR-31 (L205):** the what's-new shelf is not a deliverable of any FR (FR-26 is the personalized view, not the public shelf); actor unclear. Fix: name the target surface, make it an explicit deliverable, state that staff create campaign URLs with zero developer steps.

**Notable 4s (real but sub-critical):**
- FR-21 (A=4): WhatsApp notification implies the WhatsApp Business/Cloud API — token lifecycle, silent failures, no developer on call. Fix: name the mechanism and a no-developer token-renewal procedure.
- FR-29 (A=4): Arabic OCR quality + mobile PDF page-anchoring genuinely uncertain; the 50-book pilot gate is why this isn't a 3.
- FR-8 (S/M=4): "clearly marked non-current" lacks content criteria — the negative test holds it up. Fix: specify badge/copy elements.
- FR-27 (S=4): "per-channel format" — channels never named. Fix: enumerate (e.g., Facebook, Instagram, WhatsApp status).
- FR-13 (M=4): "Login works" is the thinnest AC in the PRD. Fix: add an owner-recoverable credential criterion.
- FR-4/FR-18 (T=4): one-line reciprocity fixes (DR-1's trace list omits FR-4; J-5's Maps-to omits FR-18).
- FR-30 (M=4): third AC clause is inert scoping note, not a test criterion. Fix: delete or convert to a checkable assertion.

On the missing-actor format issue (FR-14–16, FR-17–31): judged as written, it does NOT hurt Specificity — the FRs are unambiguous in context; FR-31 is the only row where actor ambiguity merges into genuine vagueness (scored for it).

#### Overall Assessment

**Severity:** Pass — 0% flagged (threshold: Critical >30%, Warning 10–30%, Pass <10%)

**Recommendation:** Functional Requirements demonstrate good SMART quality overall. A trace-consistency sweep (fix FR-12's phantom SC, repair four unreciprocated citations, give FR-28/FR-31 a journey or an honest SC) plus two one-line AC tightenings (FR-6, FR-29) would lift the sub-4 cohort of seven FRs to clean 4+ territory.

### Holistic Quality Assessment

Methodology: Advanced Elicitation multi-perspective evaluation (User Persona Focus Group — the PRD's own personas reading it; Cross-Functional War Room — PM/engineer/designer judging downstream readiness; Challenge from Critical Perspective; Critique and Refine), run autonomously with prior systematic findings as context.

#### Document Flow & Coherence

**Assessment:** Good

The document tells a genuinely cohesive story: problem (L15) → vision → success (L21–34) → scope (L38–58) → journeys (L77–87) → domain → innovation → platform → requirements. 

**Strengths:**
- Narrative arc with real bidirectional linkage — the migration thread is fully reciprocated both ways: SC-6 (L28) ← FR-14/15/16 (L178–180) ← J-9 (L87) ← SC-2/SC-6. Every section feeds the next: §2's Release column links to §3; §4's universal "no onboarding" (L75) bridges from §3's account rejection (L64); §5 opens with explicit domain-scoping rationale (L91); §7 declares its handoff to architecture (L134); §8 states its own contract (L149).
- Consistent voice and ID discipline — release names repeat verbatim across §1/§3/§8 (L15, L38, L52, L56, L182, L196); personas stay in character from §1 through §4; SC/J/DR/FR/NFR namespaces consistent; cross-section facts agree (DR-3's single server L95 ↔ §7's single droplet L136).
- Exemplary scope discipline as a narrative device — firm rejections (L60–67) and the R1→R2 decision gate (L50) make boundaries part of the story, preventing downstream relitigation.
- SMART criteria framed with a prose preface (L19) setting reader expectations.

**Areas for Improvement:**
- The Haj Larbi thread snaps: J-3 opens with "category / what's-new" (L81) at R1/R2, but no FR defines that surface — FR-26 is the R3 personalized variant (L200); FR-31 references "the what's-new shelf" (L205) only as an ad landing target.
- Phantom trace second break: FR-12's "SC (bookshop)" (L171) matches no SC ID.
- Terminology drift: "Gulf welcome-mat page" (L54) vs "Gulf welcome mat" (L194) vs "GCC welcome mat" (L85); "what's-new" (L81) vs "what's-new shelf" (L205) vs "Restock Radar" (L200) with no stated relationship.
- Minor voice self-contradiction: §8's preamble claims "Requirement-level (not branding) language throughout" (L149), yet FR-21 says "parrot notification" (L190) and FR-29 embeds "Filigrane Fortress" (L203).
- Asymmetric scope formatting: R1 is a 9-item numbered list (L40–48) while R2/R3 are dense paragraphs (L54, L58).

#### Dual Audience Effectiveness

**For Humans:**
- Executive-friendly: yes — §1 is a self-contained paragraph (L15) carrying problem, differentiators, users, releases; SCs phrased as business outcomes ("The owner stops calling his nephew," L26).
- Developer clarity: strong — all 31 FRs carry acceptance criteria; §7 hands over binding stack constraints (L136–141). Gaps: actor framing dropped in three FR tables (L176, L184, L198); NFR-10 upload limits unstated (L222).
- Designer clarity: strong — personas arrive with time/device/network context (L79); reference viewport fixed (L122); WCAG 2.1 AA + RTL specified (L145); UI patterns named (three taps of truth L54; 4-hour visual flag L189). One hole: the what's-new shelf has no defined surface to design.
- Stakeholder decision-making: strong — per-release go/no-go via the decision gate (L50) + release-tagged SCs; firm rejections (L60–67) pre-close debates.

**For LLMs:**
- Machine-readable structure: excellent — nine level-2 headers, consistent ID-column tables, stable namespaces; one phantom ID (L171).
- UX readiness: high — journeys give steps + success signals + release (L79–87); J-1, J-2, J-5 would generate cleanly. Friction: the what's-new shelf would get designed twice (J-3 L81 and FR-31 L205) with no way to know they should match.
- Architecture readiness: high — §7 explicitly binds and defers (L134); NFRs carry load/uptime/backup numbers. Friction: DR-3 not implementation-grade (L95); NFR-17 one-action deletion (L229) contradicts NFR-7 daily backups (L219) with no stated reconciliation; NFR-10 forces guessing.
- Epic/story readiness: mostly clean — four resist clean breakdown: the what's-new shelf (no FR exists; an epic generator must invent it from L81/L205 fragments); FR-29's "relevant" (L203) has no definition-of-done; FR-28/FR-31 journey-orphaned (L202, L205); FR-9 composite whose AC depends on FR-10/FR-11 (L168).

**Dual Audience Score:** 4/5

#### BMAD PRD Principles Compliance

| Principle | Status | Notes |
|-----------|--------|-------|
| Information Density | Met | 0 anti-pattern violations; every section carries signal; §1 compresses the whole plan into one paragraph (L15) |
| Measurability | Partial | 34 systemic violations (18 actorless FRs via 3 table headers L176/184/198; 14 NFRs missing context notes — NFR-6 L218 shows the missing pattern; FR-29 "relevant" L203; NFR-10 unstated limits L222). The SCs themselves are exemplary (L23–34) |
| Traceability | Partial | 0 orphan FRs, but J-3 what's-new has no FR (L81, L205); FR-12 phantom SC (L171); FR-28/31 journey-orphaned (L202, L205); 4 unreciprocated traces; FR-31's "SC-11 (Meta ads alignment)" (L205) cites an SC whose text (L33) never mentions ads |
| Domain Awareness | Partial | 6/6 applicable sections present; LegalTech-vs-publishing scoping genuinely smart (L91); but DR-3's Law 09-08 treatment materially incomplete (L95): no retention duration, no access/rectification path, no CNDP formality; deletion-vs-backups unresolved (L229 vs L219) |
| Zero Anti-Patterns | Met | 0 violations; implementation quarantined in §7 under an explicit handoff banner (L134) |
| Dual Audience | Met | Serves executives (L15), designers (L79–87, L122, L145), engineers (L136–141) from one document; residual machine-side friction charged to Traceability/Measurability to avoid double-counting |
| Markdown Format | Met | Complete 9-section BMAD structure; consistent tables; frontmatter with status + generator provenance (L1–9); 100% web-app section coverage |

**Principles Met:** 4/7 (3 Partial)

#### Overall Quality Rating

**Rating:** 4/5 — Good

Justification: genuine strengths are top-tier — complete 9-section structure, zero density violations, near-complete brief coverage, 12 SMART criteria averaging 4.8/5 with testable acceptance criteria on all 31 FRs, and a narrative coherent across 230 lines. Defects are real but shallow and cheaply fixable: inconsistent actor convention, missing NFR context notes, a handful of trace-hygiene breaks, one materially incomplete legal requirement (DR-3, L95). None threaten product direction, but the machine-consumption layer is measurably dirtier than the human layer — a downstream agent would trip on the what's-new hole (L81, L205), the phantom citation (L171), and the 09-08 gap (L95) within its first hour. That is a strong document needing one focused refinement pass, not an exemplary one — hence 4, not 5; density, coverage, and SMART quality keep it clearly above 3.

#### Top 3 Improvements

1. **Close the what's-new gap with an explicit FR, and reconcile it with Restock Radar.**
   The only user-visible surface promised in two places — J-3's restock journey opens with it (L81) and FR-31 lands paid campaigns on it (L205) — with no FR defining contents, placement, or release. UX will design it inconsistently, the epic generator must invent scope, and R3 ad spend depends on a surface nobody owns. How: add one FR specifying the shelf (contents: new editions + restocks; time window; placement), state its release (J-3 implies R1/R2, FR-31 implies R3 — pick one or phase it explicitly), state its relationship to FR-26's personalized Restock Radar (same surface with personalization layered on, or distinct components), and point FR-31's trace at the new FR.

2. **Run a one-pass machine-hygiene sweep across §8/§9.**
   The measurability (34) and traceability findings are systemic but mechanical, and they are exactly what an LLM epic/story generator reads first. A phantom ID (L171) or journey-orphaned FR (L202, L205) causes dropped or misattributed scope; missing actors (L176/184/198) create ambiguous story ownership; "relevant" (L203) and unstated upload limits (L222) block definition-of-done. One editorial pass clears all of it without touching product direction: replace "SC (bookshop)" with its real target; add J-x traces to FR-28/FR-31 and reciprocate the 4 one-directional traces; give the three actor-less table headers "users can…/staff can…" framing; add context notes to the 14 bare NFRs using NFR-6's pattern; make FR-29's relevance measurable (e.g., "target title present in top-N hits on a 20-query pilot set"); state NFR-10's actual type/size limits.

3. **Complete DR-3 (Law 09-08) to implementation grade.**
   The one domain requirement a compliance reviewer would reject — and it hides a genuine engineering contradiction: NFR-17 promises one-action customer-data deletion (L229) while NFR-7 mandates daily backups (L219); deleted data persists in backups with no stated erasure rule. How: extend DR-3 with four sentences — a retention duration for order data; the customer's access/rectification path as a staff action alongside deletion; the CNDP declaration/regime formality; and a backup-vs-erasure rule (e.g., rotation period after which deletion propagates, or a documented accepted exception).

#### Summary

**This PRD is:** Good — structurally complete, dense, and genuinely coherent, with top-tier SMART criteria and testable requirements, held back from Excellent only by a set of systemic but cheaply fixable machine-consumption defects and one incomplete legal domain requirement.

**To make it great:** Focus on the top 3 improvements above.

### Completeness Validation

#### Template Completeness

**Template Variables Found:** 0 ✓ — grep sweeps for `\{\{`, `\{[a-z_]+\}`, `[placeholder`, TODO/TBD/XXX/FIXME, "will be filled", "content will be appended", HTML comments → no matches. Three bracketed texts judged intentional: "Distribué pour [X]" (L41, L156 — attribution-contrast phrasing used consistently in scope and FR-2 AC), "[metric] [condition] [measurement method]" (L209 — §9's format descriptor, instantiated by all 18 NFRs), and the `generator:` frontmatter path (L5).

#### Content Completeness by Section

**Executive Summary:** Complete — L15 carries problem, solution, 4 differentiators, 5 target-user groups, 3-release plan.
**Success Criteria:** Complete — SC-1…SC-12 (L23–34); every row has measurement method + target, release, trace; no empty cells.
**Product Scope:** Complete — R1 items 1–9 (L40–48); decision gate (L50); R2 (L52–54); R3 (L56–58); out-of-scope (L60–67); Beyond (L69–71).
**User Journeys:** Complete — J-1…J-9 (L79–87); all 6 columns populated in every row.
**Domain Requirements:** Complete — DR-1…DR-6 (L93–98), each with obligation + mechanism (DR-1 self-traces to SC-5/FR-10/FR-15/FR-29).
**Innovation Analysis:** Complete — 4-column comparison table, 6 dimensions, all cells filled (L104–109); 4 novel approaches (L113–116).
**Project-Type Requirements:** Complete — platform/devices (L120–124), SEO (L126–132), stack constraints (L134–141), accessibility (L143–145).
**Functional Requirements:** Complete — FR-1…FR-31 (L155–205); all rows have capability + acceptance criteria + trace + release; zero empty interior cells (awk-verified).
**Non-Functional Requirements:** Complete — NFR-1…NFR-18 (L213–230); each with metric + condition + named measurement method.

#### Section-Specific Completeness

**Success Criteria Measurability:** All (12/12) — softest is SC-8 (L30, "rising trend" directional with no numeric threshold, but carries a measurement method: ledger source report month-over-month).
**User Journeys Coverage:** Yes — every §1 target user has a journey: students→J-1; attorneys→J-2/J-8; bookshops→J-3; professor ambassador-authors→J-6; GCC buyers→J-7; plus internal users J-4/J-5/J-9.
**FRs Cover MVP Scope:** Yes — all 9 R1 items backed (item 1→FR-2+NFR-1/2/3/18; 2→FR-2/3/8/12; 3→FR-4; 4→FR-5; 5→FR-7; 6→FR-6; 7→FR-9/10/11/13; 8→FR-14/15; 9→FR-16).
**NFRs Have Specific Criteria:** All (18/18) — every NFR carries a numeric threshold and a named verification method.

#### Frontmatter Completeness

**stepsCompleted:** Missing — expected: the lite generator is single-turn and does no multi-step workflow state tracking (grep-verified absent). Only matters if downstream BMAD tooling consumes workflow state.
**classification:** Missing as a nested block; flat functional equivalents Present — `projectType: Web App` (L6) and `domain: Legal publishing / bookselling (Arabic-first, Morocco)` (L7).
**inputDocuments:** Present — product brief tracked (L4).
**date:** Present — 2026-11-22 (L2).
Also present: `author: BMad` (L3), `generator: _bmad/lite/create-prd.md` (L5), `status: draft-for-review` set ✓ (L8).

**Frontmatter Completeness:** 3/4 (fourth present as flat equivalent)

#### Completeness Summary

**Overall Completeness:** 100% (9/9 sections complete; every table row fully populated; 0 template variables)

**Critical Gaps:** 0

**Minor Gaps:** 3
1. FR-12 trace (L171) — "SC (bookshop)" does not resolve to any SC ID: a filled but malformed cross-reference. One-word fix (e.g., `J-3; SC-8` — J-3 already maps to SC-8 at L81 — or drop the SC ref).
2. `stepsCompleted` absent from frontmatter — provenance consequence of single-turn lite generation; add only if the next workflow step reads it.
3. SC-8 (L30) target directional, no numeric threshold — measurable via its method, but the softest criterion in §2.

**Severity:** Pass — the Critical triggers (template variables, missing critical sections) are absent; the three items are quality/provenance advisories, not completeness gaps. Transparency note: under the strictest rubric reading, the malformed FR-12 trace could be counted as a minor gap making the label Warning; the judgment here is that a filled-but-loose reference does not make the section incomplete.

**Recommendation:** PRD is complete with all required sections and content present. Approve through the final gate; optionally normalize FR-12's trace and add `stepsCompleted` only if downstream tooling reads it. Neither blocks progression to architecture.

## Validation Summary

### Quick Results

| Check | Result |
|-------|--------|
| Format | BMAD Standard — 6/6 core sections + all 3 conditional sections |
| Information Density | Pass — 0 anti-pattern violations |
| Product Brief Coverage | Very high — 0 critical/moderate gaps, 7 informational, 5 benign divergences |
| Measurability | **Critical** — 34 violations, systemic but mechanical (18 actorless FRs, 14 NFRs missing context, FR-29 "relevant", NFR-10 unstated limits) |
| Traceability | Warning — 9 issues; 0 orphan FRs; J-3 what's-new gap, FR-12 phantom SC, FR-28/31 journey-orphaned, 4 unreciprocated traces |
| Implementation Leakage | Pass — 0 violations; stack properly quarantined in §7 |
| Domain Compliance | Warning — 6/6 applicable sections present; Law 09-08 materially incomplete (4 gaps) |
| Project-Type Compliance (web_app) | Pass — 100%, 5/5 required sections |
| SMART Quality | Pass — 0/31 FRs flagged; overall average 4.8/5.0 |
| Holistic Quality | 4/5 — Good |
| Completeness | Pass — 100% (9/9 sections, 0 template variables, 0 critical gaps) |

### Critical Issues (document-level)

None that block fitness for purpose. The one subsystem Critical (Measurability) is driven by two systemic, cheaply fixable patterns — the actor convention silently dropped from three of five FR tables, and context notes present in only 4 of 18 NFRs — plus two localized defects (FR-29's unmeasured "relevant", NFR-10's unstated upload limits). The whole-document judgment: the PRD remains consumable; a downstream agent would stumble on specific, named spots, not systemic unreadability.

### Warnings

1. **Traceability (9 issues):** J-3's what's-new surface has no R1/R2 FR (defined by no FR anywhere — the shared brief/PRD ambiguity); FR-12 traces to a phantom "SC (bookshop)"; FR-28/FR-31 are journey-orphaned; FR-6/13/18/26 traces unreciprocated; FR-31's "SC-11 (Meta ads alignment)" cites an SC that measures no ad landings.
2. **Domain (Law 09-08):** retention duration, access/rectification rights, CNDP prior-declaration formality, and deletion-vs-backups reconciliation all absent (DR-3 covers minimization + deletion only).
3. **Measurability patterns:** as above; one editorial pass clears all 34.

### Strengths

- Complete 9-section BMAD structure with a genuinely coherent narrative arc (problem → vision → success → scope → journeys → domain → platform → requirements), including bidirectionally reciprocated threads like the migration chain (SC-6 ← FR-14/15/16 ← J-9).
- Zero density violations; zero implementation leakage; 100% completeness; zero orphan FRs.
- Near-complete brief coverage with the PRD adding legitimate rigor the brief lacks (SC-6, DR-1–DR-6, six new NFRs).
- SMART quality: 12 exemplary success criteria (all measurable with methods); 31 FRs averaging 4.8/5.0 with testable acceptance criteria throughout.
- Smart domain self-classification: legaltech signals lexically present, legal-practice substance correctly excluded, the publishing/Moroccan e-commerce regime correctly substituted — verified against the CSV signal lists.
- Exemplary scope discipline: firm rejections + decision gate pre-close downstream debates.

### Holistic Quality Rating

**4/5 — Good.** Structurally complete, dense, coherent, top-tier SMART criteria — held back from Excellent by cheaply fixable machine-consumption defects and one incomplete legal requirement.

### Top 3 Improvements

1. **Close the what's-new gap** — add an explicit FR defining the shelf (contents, release, placement), reconcile it with FR-26's personalized Restock Radar, and point FR-31's trace at it.
2. **Run a one-pass machine-hygiene sweep across §8/§9** — fix FR-12's phantom SC; add J-x traces to FR-28/31 and reciprocate the four one-directional traces; restore "users can…/staff can…" actor framing in the three bare table headers; add context notes to 14 NFRs (NFR-6 is the pattern); make FR-29's relevance measurable; state NFR-10's limits.
3. **Complete DR-3 (Law 09-08) to implementation grade** — retention duration, access/rectification path, CNDP formality, and a backup-vs-erasure rule reconciling NFR-17 deletion with NFR-7 daily backups.

### Overall Verdict

**Warning — the PRD is usable and strong, needing one focused refinement pass before downstream consumption.** The document's substance (vision, scope, journeys, requirements quality) is excellent; its defects are mechanical (trace hygiene, actor conventions, NFR context) plus one materially incomplete legal requirement. All fixes are enumerable, none threaten product direction, and none block progression to architecture — but addressing the top 3 improvements first will make UX design, architecture, and epic/story generation substantially cleaner.
