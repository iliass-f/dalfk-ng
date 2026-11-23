# ☀️ Morning Briefing — STOP 3 reached (2026-11-23, ~01:14)

**TL;DR: Ralph completed Epic 2 AND Epic 3 overnight — 22/44, exactly halfway —
and was SIGTERM'd by the watcher at the 3.4 boundary, exactly as the owner
requested. He never touched Epic 4 / DigitalOcean. The next human gate is NOW.**

## What landed since yesterday evening (9 commits, unpushed)

| Story | Commit |
|---|---|
| 2.2 Admin RTL shell + session-gated book list | `cbac22c` |
| 2.5 Scanner bridge, phone jacket capture, ingest jobs | `4d2020d` |
| 2.6 Manager-flag account roster + QR re-issue | `3c22022` |
| 2.7 Self-serve recovery (magic link + SSH fallback, local mail-catcher — real SMTP deliberately deferred) | `d8b0b15` |
| 3.1 Legacy catalog import + dry-run report + reconciliation | `fcf3d51` |
| 3.2 Legacy media migration through the watermarking pipeline | `5d7f689` |
| 3.3 Single-hop 301 map + Caddy wiring + canonical validation | `4a01dae` |
| 3.4 Cutover runbook — scripted rehearsal + evidence bundle | `ea4399b` |

Session-authored commits already on `origin/main`: `d9c22fc` (gitignore
hygiene), `ae693bd` (TEST_COMMAND), `75f20c2` (CI cache-lock fix). CI is green
through `75f20c2`.

## Verification evidence already gathered (dry-runs, read-only)

- **Data (3.1)**: 2,100 books (2,088 active) / 989 authors / 306 categories /
  122 publishers — **0 skipped, 0 warnings**, 50/50 field spot-checks clean.
  Reports: `/private/var/folders/ym/.../T/opencode/import-dryrun.json`
- **Media (3.2)**: front 2,100/2,100 · back 2,100/2,100 · summaries 1,254/1,257
  — **3 skips, all with reasons** (JPGs filed as summaries in the legacy site:
  legacyId 461, 497 + 1 more). Orphan note: media tree holds 1,386 summaries,
  the dump references 1,257 (un-referenced extras are ignored by design).
  Report: `.../T/opencode/media-dryrun.json`
- **Legacy URL pattern recovered without Django code**: `books_book` has NO
  slug column (dump-verified) and the live site confirms ID-based URLs —
  `/book/2128` etc. (nav: `/book/`, `/author/`, `/catalogue/`, `/about`).
  The 301 map joins on the same legacy ID (new slugs are `legacy-{id}-…`).

## Two open product questions for the STOP 3 review

1. **Legacy image URLs** (`/media/photos/…`, Google Images traffic): mapped or
   accepted loss?
2. **Slug strategy**: imported books are `/books/legacy-{id}` (Arabic titles
   yield no ASCII tail). Old rankings ride the 301s either way; readable Arabic
   slugs would help *future* SEO. Any change = `bmad-bmm-correct-course`
   BEFORE the cutover freezes the 301 map.

## ☀️ Owner's morning checklist (~1h)

1. ☕ Say **"push"** — sends the 9 commits to CI (first verdict on Epic 2+3)
2. 🌊 DigitalOcean account → **2 GB droplet** (Ubuntu LTS, Frankfurt/Paris region)
3. 🔑 Session generates the SSH keypair; private key goes somewhere safe
4. 🌐 Locate the **daralafak.com DNS/registrar login** (access only — no flip)
5. 📖 Review the migration evidence above + pick ~10 books you personally know
6. ▶️ THEN resume: `bmalph run` → Story 4.1 provisions the droplet (Ansible:
   provision → harden → docker → stack → seed-restore)

## Reminders

- Dev compose stack is DOWN (`docker compose -f deploy/compose.dev.yaml up -d`
  boots warm; local owner login: `owner` / `07614afbc182` + authenticator —
  the phone IS enrolled)
- **Do NOT resume Ralph before the droplet exists** — 4.1's ACs presuppose it
- Real SMTP creds: still deferred, required only at cutover (STOP 4)
- Next stop after this one: **STOP 4 (~#27–28)** — CNDP filing (hard gate
  before Story 5.5), DNS flip, Let's Encrypt, UptimeRobot, rclone/R2,
  R1→R2 formal decision
