# Session Handoff v4 — dalfk-ng (BMAD/BMALPH accompaniment)

_Updated: 2026-11-23 ~19:30. Supersedes v3.1 (fully ingested). Ralph is
PAUSED mid-Story-4.2 by owner request; the production deploy is staged but
NOT executed — it waits on one owner action (a new DO token with
`firewall:read`). Read this whole file, then execute "The path"._

## What this project is

Dar Al Afak (Moroccan legal-book publisher) rebuild: legacy Django 2.0 site →
React Router 7 (public) + React admin + FastAPI/SQLAlchemy/SQLite, deployed as
a Compose stack (Caddy + app + event-driven builder + VictoriaMetrics/Logs +
Grafana + self-hosted ntfy). Owner-run ("Zero-Nephew" bar). Arabic RTL, WCAG
AA, SEO preservation via 301 redirects. Driven by BMAD planning artifacts +
the Ralph autonomous loop (`bmalph run`). Owner budget decision: **1 GB class
droplet on Debian 13** (decision C — swap load-bearing, Story 4.5 measures the
real box, a 2 GB bump at the 4.6 flip gate is pre-authorized).

## State snapshot (verified, not assumed)

- **29/50 stories done** — Epics 1–3 + stories 1.12–1.17 + 4.1. Ralph paused
  (`status.json`: stopped/SIGTERM, loop 3) **mid-Story-4.2** (Self-Hosted
  Observability Plane): its in-flight work sits UNCOMMITTED in the tree
  (server/app/observability.py, stats surfaces, Grafana provisioning,
  stack-role edits…). **Never discard it; never commit it piecemeal** —
  resuming `bmalph run` continues 4.2 and the loop finishes it as one story.
- **The 2026-11-23 owner session landed, all CI-green:**
  - The five adjustment fixes (publisher name → دار الآفاق المغربية;
    stock-filter views prerendered; look-inside copy says فهرس; the REAL
    seal traced from the owner's PSD + an SVG-sprite refactor after the
    perf budget caught 25 inline copies per catalog page; favicon lean).
  - Story 1.17 (About page) — added to the ledger, implemented, done.
  - Decision C (1 GB Debian 13 envelope) + SMTP resolution (owner Gmail →
    uncle's Gmail later → customer mail revisited R2) recorded in the
    epics decision record; architecture sizing note amended in place.
  - Guardrails: the DO token contract is create-only (see below), 4.1 AC
    amended, cutover checklist gains the unused-CNAMEs note (gestion/logs).
- **Deploy status: staged, NOT executed.** Story 4.1's playbook had two
  real bugs found on the first live attempts, both fixed by session
  commits (never hindering the loop — pause → fix → resume is pending):
  1. `1ce9524` — the droplet lookup filtered by name, and the DO module
     *errors on not-found*: the first run could never pass. Fixed to list
     all droplets and let the existing tag/name classification decide.
  2. `93c8929` (docs) — the community.digitalocean droplet module GETs
     `/firewalls` **unconditionally** on every create, so the token also
     needs `firewall:read` (read-only). provision.env.example + 4.1 AC
     updated.
- **CI**: green through the docs pushes; a `Deploy` workflow run shows ok —
  that is the designed green no-op (no `DO_API_TOKEN` repository secret
  yet → `deploy_enabled=false`). The CI deploy path can never do the FIRST
  provisioning anyway: it swaps seed-restore off (the legacy dump is never
  in the repo). **First provisioning = local deploy.sh, always.**

## The path (owner-approved shape)

1. **Owner action (the only blocker)**: DO console → API → new token,
   Custom Scopes: `droplet:create` · `droplet:read` · `ssh_key:read` ·
   **`firewall:read`** (read-only, required by the community module).
   NO delete/update scopes — that is the guardrail that keeps the legacy
   9-year droplet untouchable. Paste into
   `~/.dalfk-secrets/provision.env` line `DO_API_TOKEN=`, delete the old
   token in the console, tell the session "token updated".
2. **Deploy from a clean worktree** (Ralph's 4.2 half-work must not leak
   into production). The session does:
   ```bash
   git worktree add /tmp/dalfk-deploy HEAD
   cp ~/.dalfk-secrets/provision.env /tmp/dalfk-deploy/provision.env
   # in the copy: LEGACY_DUMP_PATH / LEGACY_MEDIA_PATH → absolute paths
   #   into the main repo (legacy_backup/ is gitignored), and append:
   #   DEPLOY_SSH_PRIVATE_KEY_FILE=/Users/fahil1/.ssh/dalfk-ng_do
   cd /tmp/dalfk-deploy
   DALFK_PROVISION_ENV=/tmp/dalfk-deploy/provision.env ./deploy/scripts/deploy.sh
   ```
   Creates the 1 GB Debian 13 droplet (tag `dalfk-ng`, create-only) →
   hardens (key-only SSH, UFW 22/80/443, 4 GB swap) → deploys the stack →
   imports the legacy catalog + media (filigrane applied by the ingest
   pipeline) → first prerender on the box. ~15–25 min. Never print the
   provision file's values.
3. **Verify serving** on the droplet IP, **then resume Ralph**
   (`bmalph run` — continues 4.2 with the live box available).
4. **Re-arm the fence at the 4.5→4.6 boundary** (pattern below): when
   Story 4.5 (Pre-Launch Load Tests) turns `[x]`, SIGTERM the loop BEFORE
   launch night — the resize decision (2 GB bump if 1 GB failed) and the
   DNS flip are owner-supervised. The SIGTERM race is benign (precedent:
   the loop's shutdown handler finishes its own commit).
   ```bash
   # fence loop (session tooling, outside the repo):
   while true; do
     if grep -q '\[x\] Story 4.5' .ralph/@fix_plan.md; then
       status=$(python3 -c "import json;print(json.load(open('.ralph/status.json')).get('status','?'))")
       if [ "$status" = "running" ] || [ "$status" = "interrupted" ]; then
         pkill -TERM -f 'ralph_loop.sh'; echo "FENCE FIRED at 4.5→4.6"; exit 0
       fi
       echo "Story 4.5 checked but Ralph already stopped ($status)"; exit 0
     fi
     sleep 300
   done
   ```
5. **Launch night (Story 4.6)**: rehearsed runbook
   (`deploy/scripts/cutover-checklist.md`) — GoDaddy edit is ONE record:
   apex `@` A 104.248.16.157 → the new droplet IP (TTL already 600; www
   follows; the unused `gestion`/`logs` CNAMEs break harmlessly — owner may
   delete them post-launch). Then: post-cutover crawl, unfreeze, **retire
   the legacy droplet after the TTL window** (recurring saving), **revoke
   the DO token** after cutover, optionally add the 3 GitHub repo secrets
   (`DO_API_TOKEN`, `DEPLOY_SSH_PRIVATE_KEY`, `DALFK_PROVISION_ENV` minus
   the token line) for the CI redeploy path.

## Lessons learned this session (append to the standing set)

- **"X runs and serves" ACs still need the live execution** (Lesson E, 5th
  strike): Story 4.1 was checked with the deploy pending owner inputs — the
  evidence is the deploy.sh run itself. Named nit, recorded here.
- **The community.digitalocean droplet module GETs `/firewalls`
  unconditionally on create** → the token needs `firewall:read` even when
  no DO cloud firewall is used (hardening is UFW on-box).
- **`digital_ocean_droplet_info` with a `name:` filter errors on
  not-found** → first-run-safe lookups must list all and filter locally.
- **`bmalph implement --force` resets ALL story checkboxes** (standing):
  after every regeneration, restore markers from the committed checkpoint
  mechanically (match `Story N.M:` prefixes) and verify the count.
- **Deploy from a clean worktree** when the loop has in-flight edits —
  never deploy a half-finished story's files.
- SSH key realities: the DO account's stored key (`macbookpro2`) matches
  NO local key — the dedicated `~/.ssh/dalfk-ng_do` (MD5
  `ed:83:81:3e:a3:02:8a:2d:26:f0:99:82:85:06:e3:6d`, pub added to DO as
  `dalfk-ng`) is the droplet key; the `ssh dalfk` alias points at it.

## Conventions (binding — carried forward verbatim)

1. Every change routes through the pipeline: nit → pause →
   `bmad-bmm-quick-dev` → resume; requirements/architecture change →
   `bmad-bmm-correct-course` → re-run sprint planning as needed →
   `bmalph implement --force` (**checkpoint/restore markers — see lessons**)
   → resume. Never hand-edit mid-run; session fixes get separate commits.
2. Never edit planning artifacts while Ralph is mid-run — pause first.
3. Verification habit: "X runs and serves" gets executed for real on the
   real stack (the deploy pending right now is exactly this).
4. BMAD workflows run in fresh sessions; validations use a stronger LLM.
5. Harness integrity: NEVER modify `.ralph/ralph_loop.sh`, drivers, lib —
   report bugs in Ralph's status block; the accompanying session fixes them
   as separate commits. `.ralphrc` edits = session lane only.

## Key facts / paths

- Plan: `_bmad-output/planning-artifacts/` (epics.md = source of truth,
  decision record carries entries 1–8 incl. sizing decision C + SMTP).
- Sprint: `_bmad-output/implementation-artifacts/sprint-status.yaml`
  (gitignored, session-maintained; reconciled to 29/50 — 1.17 + 4.1 done,
  4.2 in-progress).
- Ralph: `.ralph/@fix_plan.md` (29 `[x]`), `status.json`, logs `.ralph/logs/`.
- Owner secrets: `~/.dalfk-secrets/provision.env` (chmod 600 — the owner's
  copy predates the guardrail comments; its `DO_API_TOKEN` line needs the
  new firewall:read token; a stale scope comment on its line ~16 is
  cosmetic). Gmail App Password inside (SMTP = owner's Gmail; the app's
  email blast radius is ONE address — the account's own `email` column,
  magic-link-only, 3/min rate limit; helpers recover by manager QR).
- Deploy: `./deploy/scripts/deploy.sh` (sources the provision env, installs
  pinned collections, runs `deploy/ansible/site.yml`: provision → harden →
  docker → stack → seed-restore). Idempotent redeploys; seed skips once
  `/srv/dalfk/.seeded` exists.
- Legacy: daralafak.com LIVE on 104.248.16.157 until the flip (ground
  truth); `legacy_backup/` (dump `daralafak_2026_11_22_21_35_27.sql` +
  media) — gitignored, the seed inputs.
- Dev stack: `docker compose -f deploy/compose.dev.yaml up -d` (Caddy
  8443/8080, real 2,100-book catalog).
- Admin roster (day one after deploy): owner bootstrapped by the playbook
  (`ADMIN_ACCOUNT_NAME=owner`, TOTP QR scanned once at first login) →
  uncle created WITH `can_manage_users`, Chafika + Mohcine without — from
  the admin Accounts page. SMTP magic link = owner's Gmail App Password.
- Build agent model: `opencode-go/deepseek-v4.1-flash` via `opencode.json`.
- CI: ~8–12 min (compose-smoke blocking). Fence: temp script
  `/private/var/folders/.../opencode/fence-46.sh` (ephemeral — recreate per
  the pattern above; it was killed with the pause).

## New-session starter prompt (paste into a fresh session)

> Read `_bmad-output/SESSION-HANDOFF.md` fully — you are accompanying me
> (the owner) on my BMAD/BMALPH project, continuing from the session that
> fixed Story 4.1's playbook bugs and staged the first production deploy.
> Context: Ralph is paused mid-4.2 (in-flight work in the tree — do not
> discard). I have generated a new DO token with firewall:read and updated
> `~/.dalfk-secrets/provision.env`. Today's order: (1) deploy from a clean
> worktree exactly as "The path" step 2 prescribes; (2) verify the site
> serves on the droplet; (3) resume `bmalph run`; (4) re-arm the fence at
> the 4.5→4.6 boundary; (5) remind me of the stop points: flip review
> before launch night (resize decision with the 4.5 measurements), CNDP
> pre-filled form at 5.5 only if checkout ships. Never edit what Ralph is
> working on mid-run; your fixes get separate commits after a pause. The
> summary viewer and author photos were verified fixed — re-test only if I
> report something broken.
