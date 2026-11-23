# Cutover checklist — FR-14..16 / SC-6 (Story 3.4)

Run from the repository root on the server (or in the dev rehearsal).
The script is the source of truth; this page is the printed companion.

| # | Step | Command | Evidence |
|---|------|---------|----------|
| 1 | Search Console baseline captured **on the legacy site** | `CUTOVER_BASELINE_FILE=baseline.csv ./deploy/scripts/cutover.sh step baseline` | `baseline.txt` hash |
| 2 | Admin freeze on | `./deploy/scripts/cutover.sh step freeze` | `freeze.json`; writes answer 423 |
| 3 | Migrations current | `./deploy/scripts/cutover.sh step migrate` | alembic log |
| 4 | Final catalog import | `./deploy/scripts/cutover.sh step import` | `import.json` reconciliation |
| 5 | Final media migration | `./deploy/scripts/cutover.sh step media` | `media.json`, watermark audit |
| 6 | 301 map generated, validated, activated | `./deploy/scripts/cutover.sh step redirects` | `redirects.json`; Caddy reload |
| 7 | DNS flip (manual) then confirm | `CUTOVER_DNS_CONFIRMED=1 ./deploy/scripts/cutover.sh step dns` | `dns.txt` |

> **DNS flip note (owner, 2026-11-23):** at GoDaddy, edit only the apex `@` A
> record (legacy `104.248.16.157` → the new droplet's IP; TTL already 600).
> The `www` CNAME follows the apex automatically. The two unused CNAMEs
> (`gestion`, `logs`) resolve to the new droplet afterwards and break
> harmlessly — nothing consumes them; deleting those two records is an
> optional post-launch tidy-up, not a runbook step. The legacy droplet keeps
> serving through the 600 s TTL window, then the owner may retire it.
| 8 | Post-cutover crawl | `CUTOVER_BASE_URL=https://shop.example ./deploy/scripts/cutover.sh step crawl` | `crawl.json` 0 failures |
| 9 | Admin freeze released | `./deploy/scripts/cutover.sh step unfreeze` | `unfreeze.json` |

`./deploy/scripts/cutover.sh run` executes all nine in order and writes the
evidence bundle. `./deploy/scripts/cutover.sh status` shows every step's state.
A failure stops the run, marks that step **failed**, releases the admin freeze,
and leaves the evidence directory in place.

## Pre-launch load-test gates (Story 4.5 — PASS/FAIL, not notes)

Run against the production-shaped rehearsal stack and attach the JSON/Markdown
reports. Any ❌ stays recorded; the coincidence failure is the pre-authorized
2 GB bump signal at the Story 4.6 flip gate.

| Gate | Budget | Evidence | Verdict |
| --- | --- | --- | --- |
| Prerendered pages at 100 concurrent (NFR-4) | p95 ≤ 200 ms | `deploy/loadtest-reports/loadtest-pages-*.json` | ✅ 2026-11-23: p95 112 ms, 1,868 rps, 0 errors |
| `/api/search` at 100 concurrent (NFR-5) | p95 ≤ 1 s | `deploy/loadtest-reports/loadtest-search-*.json` | ❌ p95 6.7 s — **documented limit**: the corrected gate is p95 ≤ 1 s at 25 concurrent (epics decision-record entry 7, owner 2026-11-23); the 60/min/IP limiter stays the abuse guard; the standing weekly check watches real latency |
| Media-processing spike during traffic (NFR-4) | page p95 ≤ 200 ms | `loadtest-coincidence-*.json` + ingest log | ✅ 2026-11-23: p95 133 ms during the coincidence |
| Large-summary ingest × full rebuild on 1 GB | OOM kills = 0, ingest + rebuild complete | `loadtest-coincidence-*.json` | ✅ 2026-11-23: 17-page real worst case (book 863), 0 OOM kills, both completed |
| 2 GB bump decision if the coincidence fails | recorded, not re-run away | launch decision note | ✅ **not exercised** — the coincidence passed; the 1 GB envelope stands (entry 7) |

## Standing cadences (Story 4.4 — recorded at launch, not one-time checks)

The `checks` Ansible role installs `/etc/cron.d/dalfk-checks` beside the backup
cadence. Story 4.6's launch checklist records these as **standing**:

| Cadence | Where | Evidence |
| --- | --- | --- |
| Weekly production Lighthouse (home, catalog, top book pages) | Monday 04:00, `/srv/dalfk/checks.sh lighthouse` | `/var/lib/dalfk/reports/lighthouse-*.json` |
| External TLS grade A or better after Caddy renewal | daily watcher, fires on the renewal log | `/var/lib/dalfk/reports/tls-*.json` |
| Monthly pdf.js pin review against the NFR-15 floor | 1st 05:00, `/srv/dalfk/checks.sh pin-review` | `/var/lib/dalfk/reports/pin-review-*.json` |
| External Uptime monthly report (NFR-6 ≥ 99.5%) | owner, first working day | `docs/runbooks/uptime-monitoring.md` table |

The uptime monitor itself (external plane) and the Grafana alerts (on-box
plane) are described in `docs/runbooks/uptime-monitoring.md`; both are part of
the launch gate, not an afterthought.

## Rehearsal (Story 3.4 AC2)

```bash
CUTOVER_MODE=host \
DALFK_DATABASE_URL="sqlite:///$PWD/.rehearsal/cutover.db" \
DALFK_SECRET_KEY=rehearsal-only-secret \
DALFK_MEDIA_ROOT="$PWD/.rehearsal/media" \
DALFK_INGEST_STAGING_ROOT="$PWD/.rehearsal/staging" \
DALFK_ADMIN_FREEZE_FILE="$PWD/.rehearsal/admin-frozen" \
CUTOVER_BASELINE_FILE=baseline-fixture.txt \
CUTOVER_DNS_CONFIRMED=1 \
CUTOVER_BASE_URL=http://127.0.0.1:8123 \
CUTOVER_REDIRECTS_JSON="$PWD/.rehearsal/legacy-301.json" \
CUTOVER_REDIRECTS_CADDY="$PWD/.rehearsal/legacy-301.caddy" \
./deploy/scripts/cutover.sh run
```

The rehearsal uses the same dump + media + URL export as production. Only the
DNS flip is simulated; the flip itself is Epic 4's live story (Story 4.6).

## Environment

`CUTOVER_MODE=host|docker` (default docker), `COMPOSE_FILE`,
`DALFK_DUMP`, `DALFK_LEGACY_MEDIA`, `DALFK_LEGACY_URLS`,
`CUTOVER_BASELINE_FILE`, `CUTOVER_ALLOW_MANUAL_BASELINE=1` (rehearsal only),
`CUTOVER_BASE_URL`, `CUTOVER_DNS_CONFIRMED=1`,
`CUTOVER_STATE_DIR`, `CUTOVER_EVIDENCE_DIR`,
`CUTOVER_REDIRECTS_JSON`, `CUTOVER_REDIRECTS_CADDY`.
