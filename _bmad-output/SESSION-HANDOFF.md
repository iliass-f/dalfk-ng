# Session Handoff v5 — dalfk-ng (BMAD/BMALPH accompaniment)

_Updated: 2026-11-23 ~23:10. Supersedes v4. **The production deploy is DONE
and the Story-4.5 load gates are recorded.** Ralph is PAUSED after Story 4.5
(circuit breaker; post-4.5 is the designed pre-launch-night state). Story
4.6 = launch night = owner-supervised. Read this whole file._

## What changed today (all verified, not assumed)

- **First provisioning completed** after nine attempts — every blocker was a
  one-time first-run playbook bug, each fixed in its own commit: DO token
  needed `tag:create` (droplet tags) + ssh keys by **fingerprint/ID only**
  (a name is rejected 422); the droplet module's post-create `power_on`
  action needs `droplet:update` → create tasks run `wait: false` + a
  read-only poll (the create-only token contract stands, never add
  `droplet:update`); `ANSIBLE_CONFIG` is pinned in deploy.sh (CWD-dependent
  before); the seed media ships as **one tar.gz** (synchronize choked on a
  legacy filename; trailing-slash `basename` yields empty); ntfy base-url
  must be pathless; control-machine inventory needs
  `ansible_connection=local`; Caddy restarts on config change (read-only
  bind mount + `admin off` make `caddy reload` impossible).
- **Box live at 46.101.185.56** (`dalfk` SSH alias… use
  `ssh -i ~/.ssh/dalfk-ng_do root@46.101.185.56`): hardened (UFW 22/80/443,
  key-only SSH), 4 GB swap, 7 services, **2,100 books / 989 authors**
  seeded (`.seeded` marker), 5,497 watermark jobs 0 failures, first
  prerender done. ACME account registered with the owner's Gmail; the site
  cert completes **automatically at the DNS flip** (launch night).
- **Stories 4.3/4.4/4.5 implemented by Ralph and committed** (e703519,
  8016587, c852028): backups/restore/weekly verification, two-plane uptime
  + standing cadences (Lighthouse weekly, TLS scan on renewal, pdf.js pin
  review), the load-test harness. All on the box via deploys.
- **Story-4.5 gates recorded (cutover-checklist.md + runbook + epics
  decision-record entry 7)**: NFR-4 pages PASS on 1 GB (p95 112 ms,
  1,868 rps, 0 errors — after three measured fixes: keep-alive load driver
  f8b8a4d, build-time `.gz` precompression + Caddy `precompressed`
  f727ed8, the legacy-301 map as one hash lookup bccacc4 — the 2,090
  linear redir routes cost ~6 ms edge CPU/request, capping ~150 rps).
  Coincidence PASS (17-page real worst case, 0 OOM kills, both complete).
  **NFR-5 at 100 concurrent FAILS on any affordable droplet** (single vCPU
  eaten by ~33 ms per-search Python; 2 workers verified no help) → owner
  verdict: **stay 1 GB, NFR-5 gate corrected to 25 concurrent**, limiter
  stays on, weekly standing check watches real search latency. The 2 GB
  pre-authorization lapsed UNUSED.
- **The rehearsal door**: removed by the owner (DNS record deleted; the
  droplet it pointed at is gone). The temp Caddy block remains in
  prod.caddy, inert — strip it at the re-provision.
- **The load-test runner droplet** was deleted by the owner along with the
  production box (see the state snapshot — the production droplet went
  with it, owner-informed). Its rehearsal SSH key was already removed
  from the legacy box's authorized_keys. Evidence reports live in
  `deploy/loadtest-reports/` (git-ignored).
- **Owner workflow directive (standing)**: local test suites on the Mac are
  the gate; identical committed bytes go straight onto the tested server
  (checksum-verified) instead of waiting for the CI→deploy round trip; CI
  keeps validating in parallel. Image-code changes still need the CI build
  (Mac is arm64, droplet amd64) — but are hot-loadable via
  `docker cp` + `docker commit` in emergencies (used once for the
  loadtest_fixture em-dash fix; converged by the next deploy).
- **Circuit breaker lesson**: it tripped on repeated benign "error" strings
  in Ralph's own TDD logs (transient lint noise it self-fixed). Harness
  internals untouched (rule); fix belongs to a fresh-session lane.
- **Post-handoff course-correct (owner, 2026-11-23 late)**: sequencing
  flipped — **Epic 5 (R2) stories now build pre-launch on the dev stack**;
  Story 4.6 launch night is owner-scheduled ("I'll say when": re-provision →
  one-shot deploy.sh → NEW IP → owner's GoDaddy flip; strip the inert
  `test.daralafak.com` block from prod.caddy at the re-provision). Recorded
  as **epics decision-record entry 8**; the fix-plan queue is reordered
  (Epic 5 first, 4.6 behind it, Epic 6 behind 4.6 — 4.6 stays
  owner-supervised, never autonomous). sprint-status.yaml synced to the
  reconciled state (33/50; epic-1 done, epic-4/5 in-progress). Ralph
  restarted on Story 5.1 (Order Ledger Core).

## The path (owner-approved shape)

1. **Launch night (Story 4.6) — supervised, owner runs it with me.**
   It now BEGINS with the re-provision (owner decision, 2026-11-23):
   create the fresh droplet → one-shot deploy.sh (~45–60 min) → note the
   NEW IP → then the rehearsed runbook
   (`deploy/scripts/cutover-checklist.md`) — the GoDaddy edit is ONE
   record: apex `@` A 104.248.16.157 → the NEW IP (TTL 600; www follows;
   unused `gestion`/`logs` CNAMEs break harmlessly, deletable
   post-launch). Then: admin TOTP re-scan on first login, post-cutover
   crawl, unfreeze, retire the legacy droplet after the TTL window,
   revoke the DO token, optionally add the 3 GitHub secrets, remove the
   temp rehearsal block from prod.caddy at the re-provision.
2. **Stop points (standing)**: flip review before launch night — DONE
   today (resize decision: 1 GB stands on evidence). CNDP pre-filled form
   at Story 5.5 only if checkout ships. SMTP resolved (owner Gmail).
3. **After 4.6**: Ralph continues Epic 5 (R2) when the owner opens it.

## State snapshot

- **33/50 stories done** (Ralph 4.2-4.5 committed; fix_plan has 30 [x]
  markers + the sprint ledger reconciled 4.1-4.5 done).
- **Ralph: stopped** (circuit breaker, post-4.5).
- **OWNER DECISION 2026-11-23 ~23:15: the production droplet was deleted
  pre-launch** (with the load-test runner). Rationale: budget-first — the
  box sat idle until launch night, and everything it held derives from
  `legacy_backup/` + the repo, so nothing was lost. **Launch night
  (Story 4.6) therefore begins with a RE-PROVISION step**: create the
  fresh dalfk-ng droplet (create-only token) → run the proven one-shot
  deploy.sh (~45–60 min: harden → stack → seed-restore with filigrane →
  prerender) → note the NEW IP → then the GoDaddy flip to that IP.
  The admin bootstrap + TOTP re-scan happens on first login (by-design
  one-shot behavior). Until launch, story work continues WITHOUT a box:
  dev stack on the Mac (`deploy/compose.dev.yaml`) + CI. If the owner
  wants Epic 5 (R2) stories before launch, that is a sequencing
  course-correct they decide; the plan's default order is 4.6 next.
- Sprint: `_bmad-output/implementation-artifacts/sprint-status.yaml`
  (4.1–4.5 done). Ralph: `.ralph/@fix_plan.md`, `status.json`, logs.
- Deploy: `./deploy/scripts/deploy.sh` from a clean worktree
  (`/tmp/dalfk-deploy` holds one; provision.env prepared inside).
  Idempotent; seed skips via `/srv/dalfk/.seeded` (fresh droplet = full
  seed again).
- Owner secrets: `~/.dalfk-secrets/provision.env` (DO token with
  droplet/ssh_key create+read, firewall/tag read — no delete/update; GHCR
  read:packages PAT; ACME_EMAIL = owner's Gmail; the
  DO_SSH_KEY_FINGERPRINTS value is the fingerprint of `dalfk-ng_do`).
- **`test.daralafak.com` DNS record was removed by the owner** — the
  rehearsal door is gone; no door cleanup remains for cutover. The temp
  Caddy block in prod.caddy is now inert (points at a hostname nobody
  resolves) — remove it at the re-provision for cleanliness (checklist).
- Fence: done (post-4.5 state reached). CI: all pushed commits green
  through f86bd5a.
- **Owner workflow directive (standing)**: local test suites on the Mac
  are the gate; identical committed bytes go straight onto a tested
  server when one exists (checksum-verified); CI validates in parallel.
  No box currently exists — deploys wait for the launch-night
  re-provision.
