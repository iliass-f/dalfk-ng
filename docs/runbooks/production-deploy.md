# نشر الإنتاج — أمر واحد (Production deployment)

**بالعربية:** الخادم ملك المتجر، ويُدار بأمر واحد. هذا الدليل يشرح تشغيل
البنية الكاملة على قطرة DigitalOcean واحدة، ثم إعادة نشر أي تحديث بالأمر نفسه.

**English:** one command turns a fresh VPS into the serving site, and the same
command remains the redeploy path forever. Ansible is the documented developer
path; `deploy/scripts/deploy.sh` is the owner's thin wrapper.

---

## 1. What you need once (المتطلبات لمرة واحدة)

| Input | Where it lives |
|---|---|
| DigitalOcean API token | `~/.dalfk-secrets/provision.env` → `DO_API_TOKEN` |
| SSH key fingerprint(s) already in DO | `provision.env` → `DO_SSH_KEY_FINGERPRINTS` |
| The private key on this machine | `provision.env` → `DEPLOY_SSH_PRIVATE_KEY_FILE` |
| Domain + ACME email | `provision.env` → `SITE_DOMAIN`, `ACME_EMAIL` |
| GHCR read token (private packages) | `provision.env` → `GHCR_USERNAME`, `GHCR_TOKEN` |
| SMTP (owner Gmail app password) | `provision.env` → `DALFK_SMTP_*` |
| Legacy dump + media (first run only) | `LEGACY_DUMP_PATH`, `LEGACY_MEDIA_PATH` |

Copy the template **outside the repo** and fill it:

```bash
# Ansible is the developer path; the wrapper only calls it.
python3 -m pip install --user ansible

mkdir -p ~/.dalfk-secrets
cp deploy/provision.env.example ~/.dalfk-secrets/provision.env
chmod 600 ~/.dalfk-secrets/provision.env
$EDITOR ~/.dalfk-secrets/provision.env
```

The DigitalOcean token is deliberately weak in the safest direction: it carries
only `droplet:create`, `droplet:read`, and `ssh_key:read`. **Delete is not
granted**, so no automation can remove the legacy droplet (or any other). After
the cutover, **revoke the token** in the DO console — a human act, on purpose.

## 2. The one command (الأمر الواحد)

```bash
./deploy/scripts/deploy.sh
```

It runs, in order:

1. **provision** — create the `dalfk-ng` droplet (1 GB, Debian 13, tagged
   `dalfk-ng`), or reuse the tagged droplet on a redeploy. A same-named droplet
   this playbook did not create aborts the run; it is never modified.
2. **harden** — key-only SSH, password login off, UFW allows only 22/80/443.
3. **docker** — Docker Engine + Compose plugin, a 4 GB swap file persisted in
   `/etc/fstab`, and `vm.swappiness=10`.
4. **stack** — write `/srv/dalfk/.env` (0600, generated secrets), pull the
   GHCR images, run `alembic upgrade head`, start app + Caddy + VictoriaMetrics
   + VictoriaLogs + Grafana + ntfy, and provision the ntfy orders-topic ACL.
5. **seed-restore** — on a fresh droplet only: copy the legacy dump/media,
   import the catalog, media (through the watermark pipeline), author photos and
   the About brand photo, then start the builder for the first on-droplet
   prerender.

A redeploy is the same command. The `.seeded` marker makes step 5 skip the
import; `provision` reuses the tagged droplet; migrations run again (idempotent).

## 3. Verifying (التحقق)

```bash
# On the droplet:
ssh root@<droplet-ip> 'cd /srv/dalfk && docker compose ps'
curl -fsS https://daralafak.com/api/health
curl -fsS https://daralafak.com/ | head
```

Expected: seven services `running` (app/builder/caddy/victoriametrics/
victorialogs/grafana/ntfy), a healthy API, and the prerendered home page. The
builder logs its first `react-router build` and then polls every 10 s.

Grafana is at `https://<domain>/grafana/` (credentials in `/srv/dalfk/.env`).
The `dalfk-health` dashboard covers request rate, error rate, latency p95,
ingest-queue health, and severity-filtered error logs. Alert rules notify the
`dalfk-alerts` contact point, which fans out to the ACL-protected ntfy
`orders` topic and the shop's mailbox (`ALERT_EMAIL`, default
`DALFK_SMTP_FROM`). The admin's «الإحصاءات» page reads the shop's own
`analytics_events` / `change_log` tables — no third-party tracker.

ntfy is at `https://<domain>/ntfy`; the device token was written once to
`/etc/dalfk/ntfy-orders-token` (0600) — copy it to the staff phone's ntfy app.

## 4. Secrets (الأسرار)

- The repo contains **no** secret. `provision.env` stays outside it.
- On the droplet, secrets live only in `/srv/dalfk/.env` (mode 0600) and
  `/srv/dalfk/secrets/` (mode 0600), generated on the first run and reused.
- `/srv/dalfk/seed/` holds the legacy dump only until the marker exists; it is
  safe to delete after a verified import.

## 5. CI deploys (النشر الآلي)

`CI` builds and pushes both images to GHCR on every merge to `main` (immutable
SHA tags + `latest`). `Deploy` waits for that CI run to succeed, then runs the
same playbook with `dalfk_seed_enabled=false` and the SHA-tagged images.

Repository secrets: `DO_API_TOKEN`, `DEPLOY_SSH_PRIVATE_KEY`, and
`DALFK_PROVISION_ENV` (the provision.env contents, without `DO_API_TOKEN`).
Without them the Deploy workflow reports `deploy_enabled=false` and exits green.

## 6. Memory note (ملاحظة الذاكرة)

At 1 GB, the controls are load-bearing, not decoration: per-service
`mem_limit`s, the 4 GB swap, the builder's `--max-old-space-size=256`, and the
builder's defer-while-ingesting rule. Story 4.5's load test measures the real
box; if it cannot hold, the pre-authorized 2 GB vertical bump happens at the
Story-4.6 flip gate.

## 7. Uptime and standing checks (المراقبة والفحوص الدورية)

The external prober (email + ntfy, 5-minute interval, NFR-6 ≥ 99.5% monthly),
the on-box Grafana alerts, and the cron cadences installed beside the backups
(weekly production Lighthouse, post-renewal TLS grade, monthly pdf.js pin
review) are documented in **`docs/runbooks/uptime-monitoring.md`**. Story 4.6's
launch checklist records them as standing, not one-time, checks.
