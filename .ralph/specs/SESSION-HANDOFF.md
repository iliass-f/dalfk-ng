# Session Handoff v3.1 — dalfk-ng (BMAD/BMALPH accompaniment)

_Updated: 2026-11-23 ~16:15. Supersedes v3's state snapshot (adjustment fixes +
Story 1.17 landed). Ralph still parked at the 1.16 → 4.1 boundary; next task =
**Story 1.17 (About page)**, then 4.1. Read this whole file, then execute "The
path"._

## What this project is

Dar Al Afak (Moroccan legal-book publisher) rebuild: legacy Django 2.0 site →
React Router 7 (public) + React admin + FastAPI/SQLAlchemy/SQLite, deployed as
a Compose stack (Caddy + app + event-driven builder + VictoriaMetrics/Logs +
Grafana + self-hosted ntfy) on a 2 GB DO droplet. Owner-run ("Zero-Nephew"
bar). Arabic RTL, WCAG AA, SEO preservation via 301 redirects. Driven by BMAD
planning artifacts + the Ralph autonomous loop (`bmalph run`).

## State snapshot (verified, not assumed)

- **27/50 stories done — Epics 1–3 + the five course-corrected stories.**
  Ralph stopped cleanly (`status.json`: stopped/SIGTERM) by the watcher at the
  1.16 → 4.1 boundary. Next task = **Story 1.17** (About page, added 2026-11-23
  post-handoff), then **4.1** (first droplet-dependent one).
- **Owner-reported adjustment batch DONE and CI-green** (through `d4023e6`):
  company name → دار الآفاق المغربية (`3da923e`); stock-filter views prerendered
  — the /catalog/stock/* 404s fixed (`63742b6`); look-inside copy says فهرس,
  never ملخّص (`907ab86`); the REAL seal traced from the owner's PSD into
  `Seal.tsx` + favicon (`970692d`). All verified live on the dev stack.
- **Story 1.17 is in the ledger** (`ed92784`) and the plan was regenerated with
  the 27 done markers restored (the `implement --force` reset hazard, handled —
  `d4023e6`). Sprint-status.yaml reconciled (1.15/1.16 done, 1.17 backlog).
- **The 2026-11-23 sprint change proposal is fully implemented**: stories
  1.12 (CSP & hydration repair), 1.13 (compose-smoke e2e through real Caddy,
  now a blocking CI job — CI runs are slower now, that's normal), 1.14 (author
  photos/bios), 1.15 (infinite scroll), 1.16 (search autocomplete). Proposal:
  `_bmad-output/planning-artifacts/sprint-change-proposal-2026-11-23.md`
  (APPROVED). Decision record appended to `epics.md`.
- **CSP amended** (architecture, Transport & security headers):
  `script-src 'self' 'unsafe-inline'` — RR7 ships per-page hydration data as
  inline scripts; a global hash list can't cover it; per-page meta CSP fails
  the two-policy intersection rule. Hydration verified by probe: 48 search
  result links, 0 console errors, JacketPairViewer opens, combobox returns
  5 books + 3 authors.
- **CI green through `d4023e6`** (all adjustment fixes + the seal + planning).
  Interleaved clean: Ralph's story commits + the session's fix commits.
- **Dev stack UP with the real catalog** (2,100 books; 1,254 watermarked
  summaries now rendered in full). Caddy on **8443** (https) / 8080 (http→308).
  Alembic `d4e5f6a7b8c9` (ingest_jobs.author_id) applied to the dev volume.
- **Author photos/bios live on the dev volume**: 70/70 portraits + 493 bios
  (ran `import_authors.py --apply` — the story's data run; verified rendering
  on `/authors/legacy-author-5/`).

## Lessons learned this session (add to the standing set)

- **Validate against the legacy site, not the generator's output** (Lesson E,
  now 4 strikes): the summary viewer rendered ONLY page 1 because the Story-1.7
  AC's "serving the PDF at page 1" was ambiguous — the legacy ground truth
  serves the whole scan. Fixed in `00d0497` (all pages, progressive, page-1
  first paint preserved).
- **Story code passing tests ≠ data ops done.** 1.14's importer was verified
  in tests but never run against the dev volume — author photos were empty
  until the data run. "X runs and serves" ACs get a real-stack execution step.
- **Slugs discovered**: Arabic-title books got bare `legacy-{legacyId}`;
  French/Latin titles got readable tails (`legacy-465-justice-fiscale-au-
  marcoc`). Our `books.id` ≠ legacy id (importer skips rows) — the SLUG carries
  the legacy id, so the 301 map stays correct. Recorded under decision ⑦.
- **Watcher race is benign**: the boundary SIGTERM landed between stage and
  commit; Ralph's own shutdown handler finished the commit. Verify after any
  race instead of hand-committing.
- `bmalph implement --force` regenerates ALL checkboxes unchecked — always
  checkpoint `@fix_plan.md` in git first and diff/restore after (done once
  this session; mechanical restore of 22 markers).

## The path (owner-approved shape)

1. **DO droplet (owner, pending)**: DigitalOcean → 2 GB Basic (Ubuntu 24.04
   LTS, Frankfurt/Paris) → SSH key **already generated**:
   `~/.ssh/dalfk-ng_do` (alias `dalfk` in `~/.ssh/config` — fill in the IP;
   public key fingerprint SHA256:9DzNL0CgCdvxCEhZcElkkbWIc4Uog9ZNPvjZ3v/4T1o).
   Owner also locates the daralafak.com DNS/registrar login (access only).
2. **Resume Ralph** (`bmalph run`) → Story 1.17 (About page) cooks first — pure
   web work, no droplet needed — then Epic 4: 4.1 (Ansible provision →
   harden → docker → stack → seed-restore; runs against the droplet), 4.2–4.5
   (observability, backups, uptime, load tests), then **4.6 = the flip**.
   Flip gate (added by the proposal): CSP-hydration verification green
   (Story 1.12 probe + 1.13 compose-smoke) before DNS flip.
3. **STOP points (keyed to stories, not counts)**: SMTP real-vs-deferred
   decision at cutover (4.6) · **CNDP prior declaration is a HARD gate inside
   Story 5.5** · R1→R2 flip review at the 4.6→5.1 boundary. Watcher pattern:
   background shell polling `.ralph/@fix_plan.md`, SIGTERM at the agreed story
   key (beware: watcher must guard "no process found" and self-stopped cases).
4. **Candidate nits for a future pause** (owner decides): summary scans that
   BEGIN with a cover page show it as page 1 (faithful to legacy; possible UX
   note later); the slug mix under decision ⑦ is now observable in the data.
5. **Post-flip (from decision ⑧)**: watch Search Console image-query traffic
   4–6 weeks; revisit the media-URL map only on material evidence.

## Conventions (binding — carried forward verbatim)

1. Every change routes through the pipeline: nit → pause →
   `bmad-bmm-quick-dev` → resume; requirements/architecture change →
   `bmad-bmm-correct-course` → re-run sprint planning as needed → `bmalph
   implement --force` (progress preserved — but verify! see lesson above) →
   resume. Never hand-edit mid-run; session fixes get separate commits.
2. Never edit planning artifacts while Ralph is mid-run — pause first.
3. Verification habit: ACs saying "X runs and serves" get executed for real on
   the real stack (this session proved it twice: author photos, summary
   viewer).
4. BMAD workflows run in fresh sessions; validations use a different/stronger
   LLM than the builder's flash model.
5. Harness integrity: NEVER modify `.ralph/ralph_loop.sh`, drivers, lib —
   bugs get reported in Ralph's status block, then fixed by the accompanying
   session as separate commits. `.ralphrc` edits = session lane only
   (precedents: CLAUDE_TIMEOUT_MINUTES=45, TEST_COMMAND).

## Key facts / paths

- Plan: `_bmad-output/planning-artifacts/` (prd, ux spec, architecture — CSP
  row amended 2026-11-23, epics.md = source of truth incl. stories 1.12–1.16 +
  decision record, readiness: READY)
- Sprint: `_bmad-output/implementation-artifacts/sprint-status.yaml`
  (gitignored, session-maintained; reconciled to 27/49 reality)
- Ralph: `.ralph/@fix_plan.md` (27/49), `@AGENT.md`, logs `.ralph/logs/`,
  status `.ralph/status.json`
- Legacy: daralafak.com (LIVE until flip — ground truth for URL patterns),
  `legacy_backup/` (dump + media). Legacy summary example:
  `/media/summaries/2026/11/19/sommaire_Y9afEcl.pdf` (book legacy-2127).
- Dev stack: `docker compose -f deploy/compose.dev.yaml up -d` (data volume
  holds the REAL imported catalog — wiping requires re-import + owner
  re-bootstrap; alembic upgrade head after pulling new migrations).
- One-off imports: bind-mount `server/migration` + `legacy_backup` into the
  app container, `PYTHONPATH=/app/server` (see `import_authors.py` usage).
- Probe pattern: `cd apps/web && node -e` with `@playwright/test` (installed),
  `ignoreHTTPSErrors`, against `https://localhost:8443`. Header search field
  is a `<details>` disclosure (click the magnifier first).
- Local admin: `owner` / password + TOTP; secret
  `2BTWTYCYIKOKFKTARYEWUXQFZK6VGZ2V` — owner must re-scan the QR (DB wipe
  invalidated the first enrollment).
- Build agent model: `opencode-go/deepseek-v4.1-flash` via project
  `opencode.json`. Adjusting-story pace: 1.12–1.16 took ~5 loops over ~2.5 h
  (bigger stories than the morning batch).
- CI note: runs now include the compose-smoke job (Story 1.13) — expect
  ~8–12 min per run, not the old ~3.

## New-session starter prompt (paste into a fresh session)

> Read `_bmad-output/SESSION-HANDOFF.md` fully — you are accompanying me (the
> owner) on my BMAD/BMALPH project, continuing from the session that ran
> correct-course on the 2026-11-23 ledger and fenced the adjustment stories.
>
> Context: Ralph is stopped at the 1.16 → 4.1 boundary (27/49 — Epics 1–3 plus
> the CSP/compose-smoke/author-photos/infinite-scroll/autocomplete stories
> complete, all CI green). Today's order: (1) verify state exactly as the
> handoff prescribes (git log, checkbox count, no ralph/bmalph processes, CI
> status); (2) walk me through creating the DO droplet and wire the IP into
> the `ssh dalfk` alias (keypair already at `~/.ssh/dalfk-ng_do`); (3) I run
> `bmalph run` — Epic 4 cooks; (4) remind me of the stop points: SMTP at
> cutover, CNDP before Story 5.5, flip review at 4.6→5.1. Fence Epic 4 with a
> watcher if I ask to stop anywhere. Never edit what Ralph is working on
> mid-run; your fixes get separate commits after a pause. Remind me: the
> summary viewer and author photos were verified fixed — re-test only if I
> report something broken.
