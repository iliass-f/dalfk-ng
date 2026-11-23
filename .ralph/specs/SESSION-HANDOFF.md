# Session Handoff v2 — dalfk-ng (BMAD/BMALPH accompaniment)

_Updated: 2026-11-23, ~01:45 — Migration dress-rehearsed on real data; two bug
fixes + one architecture conflict (CSP) found and routed. Ralph stopped at
STOP 3 (22/44). Read this whole file, then execute "The path" below._

## What this project is

Dar Al Afak (Moroccan legal-book publisher) rebuild: legacy Django 2.0 site →
React Router 7 (public) + React admin + FastAPI/SQLAlchemy/SQLite, deployed as a
Compose stack (Caddy + app + event-driven builder + VictoriaMetrics/Logs +
Grafana + self-hosted ntfy) on a 2 GB DO droplet. Owner-run ("Zero-Nephew" bar:
no developer needed for routine operations). Arabic RTL, WCAG AA, SEO-preservation
via 301 redirects. Driven by BMAD planning artifacts + the Ralph autonomous loop.

## State snapshot (verified, not assumed)

- **22/44 stories — Epic 1 + 2 + 3 COMPLETE.** Ralph SIGTERM'd by the watcher
  at the 3.4 boundary (01:13), clean exit (`status.json`: stopped/SIGTERM),
  never touched Epic 4/DO. Resuming = `bmalph run` (owner's terminal).
- **Dev stack UP with the REAL catalog**: 2,100 books, 2,100 front + 2,100 back
  covers, 1,254 watermarked summary PDFs (median 453 KB), NFR-8 audit
  5,430/5,430 passed, 0 missing. Bookmark test verified:
  `/book/2128 → 301 → /books/legacy-2128 → 200` (single hop).
- **Local admin**: `owner` / `07614afbc182` + TOTP. Secret
  `2BTWTYCYIKOKFKTARYEWUXQFZK6VGZ2V` (QR opened in Preview from
  `/private/var/folders/ym/.../T/opencode/owner-totp-v2.png`) — the DB wipe
  invalidated the FIRST enrollment; owner must re-scan. Owner signs in with
  password + code; helper accounts are TOTP-only (no password).
- **Git**: private repo `iliass-f/dalfk-ng`; CI green through `75f20c2`;
  **10 commits unpushed** (8 story commits 2.2→3.4 + fixes `aeec64d`,
  `668cc82`). Owner says "push" → push + report CI.
- **Search measured**: FTS5 live query 17–38 ms (budget NFR-4: 200 ms p95);
  index re-syncs by construction at query time (`ensure_index` in
  `services/search.py` line 227 — check-before-read against the ChangeLog).

## ⚠️ OPEN BLOCKER: CSP blocks hydration site-wide (owner-discovered)

**Symptom**: `/search/?q=…` renders empty results; zero interactivity anywhere
(mobile menu, JacketPairViewer/back covers, eventually cart). Headless probe
(Playwright, 2026-11-23): 8 × console error "Executing inline script violates
CSP directive 'script-src 'self''".

**Root cause**: RR7 prerendering ships hydration data as INLINE `<script>`s;
Caddy's CSP header (architecture doc line 220, verbatim `script-src 'self'`)
blocks them → React never hydrates on ANY page. CI is structurally blind: e2e
gates run without Caddy (no CSP header), the no-JS gate tests content-in-HTML
by design, so everything stayed green.

**Why NOT a quick fix**: `unsafe-inline` would contradict the architecture
decision AND the Story-1.1 CI test asserts the security-header set against the
Caddyfile. This is an ARCHITECTURE conflict → routes through
`bmad-bmm-correct-course`, never a hand-edit. (The two bug fixes this session
were different in kind: plain code bugs vs story ACs — safe lane.)

## 📋 THE CORRECTION LEDGER (correct-course batch — execute tomorrow)

**A. Architecture amendment**: ① CSP vs hydration (architecture line 220) —
   recommended: **builder-generated CSP hashes** (builder computes the inline
   scripts' sha256 after each build → emits a CSP snippet → Caddyfile imports
   it; keeps the pdf.js strict-CSP threat posture). `unsafe-inline` = fallback
   with documented justification. Nonce = rejected (RR7 support unclear).
   ⚠️ Known wrinkle for the session: hydration data differs PER PAGE, so one
   global hash list cannot cover it — research the per-page `<meta>` CSP or
   accept the fallback; that trade-off is exactly what the session decides.

**B. New stories, sequenced**: ② **CSP fix** (implements ①) — HARD GATE: lands
   BEFORE Epic 5's first interactive story and before the flip. ③
   **Compose-smoke e2e**: hydration check through the real Caddy stack —
   closes the "CI can't see Caddy bugs" class (3 strikes now: Docker pair,
   301 pattern, CSP). ④ **Author photos + bios**: legacy `authors_author` has
   `photo` + `description` (NOT NULL — all 989 authors have both); the
   importer maps ONLY `name`; new model fields (`photo_path`, `bio`) sit
   empty. Decide ingestion path (direct copy vs new MediaKind; author photos
   presumably not seal-watermarked) + reconcile 989/989 + verify the files
   exist in `legacy_backup/media/`. ⑤ **Infinite scroll** over static
   pagination (fetch next page's `.data`, pushState, no-JS keeps pagination
   links) — after CSP. ⑥ **Search autocomplete**: `/api/suggest` (top 5
   books + 3 authors), debounced + AbortController, RTL WCAG combobox,
   Enter → `/search/?q=`, rate-limit tuning (60/min/IP too tight for typing)
   — after CSP.

**C. Owner product decisions (same sitting)**: ⑦ **slug strategy** — imported
   books are `/books/legacy-{id}` (Arabic titles yield no ASCII tail);
   readable Arabic slugs = future-SEO win but MUST be decided before the 301
   map freezes at cutover. ⑧ **legacy `/media/*` image URLs** (Google Images
   traffic): map them or accept the loss.

**D. Already fixed (no action — for the record)**: `aeec64d` (301 map pattern:
   live site serves `/book/{id}` only — plural/slash forms 404 on
   daralafak.com), `668cc82` (listing API now stats the derived variant and
   falls back to the canonical asset — legacy covers are 209×300, no
   breakpoint siblings exist), plus harness fixes `d9c22fc`/`ae693bd`/
   `75f20c2`.

**E. Lessons to preserve**: validate generated artifacts (maps, CSP, URLs)
   against the LIVE legacy site / real stack, never against the generator's
   own output — a self-consistent list passes a self-referential crawl. Three
   strikes of the same class: Docker pair, 301 pattern, CSP.

## The path (owner-approved shape: "fence the kitchen")

1. **Fresh session #1 — `bmad-bmm-correct-course`** with the ledger above
   (A–C). Output: amended architecture line 220 + new/adjusted story ACs
   (②③④⑤⑥) + re-run sprint planning slice + updated sprint-status.yaml.
2. **Say "push"** — 10 commits to CI (first verdict on Epic 2+3 + fixes).
3. **DO checklist (owner)**: DigitalOcean account → 2 GB droplet (Ubuntu LTS,
   Frankfurt/Paris region). Session generates the SSH keypair; owner keeps
   the private key safe. Owner locates the daralafak.com DNS/registrar login
   (access only — no flip).
4. **Resume Ralph** (`bmalph run`) → Epic 4 cooks (4.1 Ansible provision →
   harden → docker → stack → seed-restore; 4.2+ backups/telemetry/load-test —
   hydration-independent).
5. **HARD GATE before Epic 5 + before the flip**: story ② (CSP) landed and
   verified by re-running the headless probe (`/search/?q=القانون` → book
   links rendered > 0, zero CSP errors; jacket-pair viewer opens; mobile menu
   works).
6. **STOP 4 (~#27–28, unchanged)**: CNDP prior declaration BEFORE Story 5.5
   (hard gate), DNS flip, Let's Encrypt, real SMTP (still deferred — Gmail
   app-password path validated: needs 2FA on the account; the mailbox is a
   recovery key, protect it), UptimeRobot, rclone → R2/B2, R1→R2 formal
   decision.

## Conventions (binding — from the original handoff, still true)

1. Every change routes through the pipeline: nit → pause →
   `bmad-bmm-quick-dev` → resume; requirements/architecture change →
   `bmad-bmm-correct-course` → re-run sprint planning as needed → `bmalph
   implement --force` (progress preserved) → resume. Never hand-edit mid-run;
   session fixes get separate commits so story commits stay clean.
2. Never edit planning artifacts while Ralph is mid-run — pause first.
3. Verification habit: ACs saying "X runs and serves" get executed for real;
   the accompanying session runs compose verifications and story reviews when
   asked.
4. BMAD workflows run in fresh sessions; validations use a different/stronger
   LLM than the builder's flash model.
5. Harness integrity: NEVER modify `.ralph/ralph_loop.sh`, drivers, lib —
   bugs get reported in Ralph's status block, then fixed by the accompanying
   session as separate commits. `.ralphrc` edits = accompanying-session lane
   only (precedents: CLAUDE_TIMEOUT_MINUTES=45, TEST_COMMAND).

## Harness lessons (committed — do not redo)

- `9ba339d`/`d9745fa`/`4901cc3`/`199273e`: response-analyzer O(n²) fix;
  CLAUDE_TIMEOUT_MINUTES=45; Dockerfile no longer prerenders at image build
  (builder prerenders against the live DB — architecture decision #1).
- `75f20c2`: CI's nohup'd `uv run uvicorn` held uv's cache lock → post-run
  `uv cache prune` timed out (300 s) and failed a green run; fixed by
  launching the background API from `server/.venv/bin/uvicorn`.
- `ae693bd`: `TEST_COMMAND` set — the loop verifies TESTS_STATUS claims with
  the real pytest suite (~10 s vs 120 s gate timeout). Ran 10× overnight, all
  pass.
- `d9c22fc`: `.ralph/` runtime churn untracked (`.last_output_length`,
  `.ralph_session_history`, `.response_analysis`).
- Watcher pattern for stop boundaries: background shell polling
  `.ralph/@fix_plan.md` every 60 s, SIGTERM at the agreed story. (Beware
  `grep -c … || echo 0` emitting "0\n0" — harmless for the [x] check.)
- Build agent model: `opencode-go/deepseek-v4.1-flash` via project
  `opencode.json`. Pace: 2.2→3.4 (8 stories) in ~65 min (loops 4–10);
  earlier stories 8–14 min each.

## Key facts / paths

- Plan: `_bmad-output/planning-artifacts/` (prd, ux spec, architecture —
  line 220 = CSP decision, epics.md = source of truth, readiness: READY)
- Sprint: `_bmad-output/implementation-artifacts/sprint-status.yaml`
- Ralph: `.ralph/@fix_plan.md` (22/44), `@AGENT.md` (Legacy Data Location +
  Self-Serve Recovery sections), logs `.ralph/logs/`, status
  `.ralph/status.json`
- Legacy: daralafak.com (LIVE until flip — it is the ground truth for URL
  patterns), `old-website-screenshots/`, `legacy_backup/` (dump
  `daralafak_2026_11_22_21_35_27.sql` + media: 4,866 photos / 1,386 summary
  files; dump references 1,257 summaries — extras are orphans by design)
- Dry-run/apply reports: `/private/var/folders/ym/.../T/opencode/*.json`
- Legacy URL truth (live-verified): `/book/{id}` → 200; `/books/{id}/` → 404;
  `/book/{id}/` → 404; no legacy sitemap/robots.txt.
- Dev stack: `docker compose -f deploy/compose.dev.yaml up -d` (warm boots;
  the data volume holds the REAL imported catalog — wiping it requires
  re-import + owner re-bootstrap).
- Importers: `server/migration/import_legacy.py` (dry-run default, `--apply`),
  `import_media.py` (`--limit N`, idempotent via alreadyPresent),
  `redirects_map.py` (`--validate`, outputs `deploy/redirects/`). The app
  image does NOT contain `server/migration` — bind-mount it
  (`-v $(pwd)/server/migration:/app/server/migration:ro`) for one-off runs.
- A headless probe pattern exists (node -e + playwright chromium, now
  installed locally) for hydration/CSP checks — reuse it for story ②'s
  verification.
- Owner's standing decisions: SMTP deferred to cutover; seal fidelity vs
  `logo_daralafak.png` deferred to end of project (keep on the list);
  SESSION-HANDOFF.md vanished once tonight (restored — watch it).
