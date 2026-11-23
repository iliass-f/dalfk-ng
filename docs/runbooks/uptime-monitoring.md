# المراقبة والجهوزية — Uptime & Production Checks Runbook

Story 4.4 / NFR-6 / NFR-1 / NFR-9 / NFR-15. **بالعربية:** ساعتان لا ساعة واحدة:
مراقب خارجي يرى الموقع من الإنترنت، ومراقبة داخلية ترى أخطاء التطبيق. إن سقطت
القطرة كلها، فالمراقب الخارجي وحده يستطيع أن يقول ذلك. هذا الدليل يشرح ضبط
المراقب الخارجي المجاني، والتنبيهات عبر البريد و ntfy، وسجلّ الشهر، والفحوص
الدورية الثلاثة التي تعمل بجانب النسخ الاحتياطي.

**English:** two planes, one owner. The external prober lives outside the
droplet and catches network/server outages; Grafana on the droplet catches
application faults (error-rate, latency, backup ageing). Every cadence below is
standing — installed by Ansible cron, not a one-time launch note.

## The two planes (الطائرتان)

| Plane | What it sees | Where it alerts | Cadence |
| --- | --- | --- | --- |
| **External** — UptimeRobot-class free prober | Droplet down, DNS/network loss, TLS/Caddy dead, `/api/health` unreachable | **email** to the shop mailbox **+ ntfy** (`uptime` topic) | every 5-minute interval |
| **On-box** — Grafana unified alerting | 5xx rate > 5%, p95 > 1 s, backup older than 36 h, ingest failures | ntfy `orders` topic + email (the same `dalfk-alerts` contact point) | continuous |

Why both: a dead droplet cannot report its own death; a live droplet with a
broken app can still answer a TCP ping. The external plane catches the first,
the on-box plane catches the second.

## 1. External prober (one-time, owner)

Use any free prober that offers HTTP monitors, email alerts and a webhook
(UptimeRobot's free tier at the time of writing, or an equivalent such as
Better Stack/Healthchecks.io). The shop's target is **NFR-6: ≥ 99.5% monthly
uptime**.

1. Create a free account with the shop's mailbox.
2. Add an **HTTP(S) monitor** (not ping):
   - URL: `https://<domain>/api/health`
   - Interval: **5 minutes**
   - Alert after: **1–2 consecutive failures** (a single blip is not an outage)
   - Method: `GET`; expected status `200`
3. Add the alert contacts:
   - **Email** → the shop mailbox (`DALFK_SMTP_FROM` / owner address).
   - **Webhook** → `https://<domain>/ntfy/uptime`
     (`/ntfy` is Caddy's proxy prefix; the `uptime` topic accepts anonymous
     **publish only** — reading requires the device token). The webhook body
     may be JSON with `title` and `message`; ntfy renders those as the
     notification. No custom headers are needed — free plans usually do not
     offer them.
   - If the prober's plan supports a second webhook, point it at the same
     `https://<domain>/ntfy/uptime`.
4. Open the prober's **public status page** and copy its URL. Paste it into
   `DALFK_UPTIME_STATUS_URL` in `provision.env` (documented, never secret), or
   keep it in the owner's bookmark file. Redeploy (or edit
   `/etc/dalfk/checks.env`) so the value is on the record.
5. Prove it: pause/resume the monitor or stop `caddy` briefly on a quiet night;
   the shop mailbox and the ntfy `uptime` topic must both notify.

Staff devices subscribe to the `uptime` topic with the existing ntfy device
token (the ACL grants that user read-only on it). The token lives at
`/etc/dalfk/ntfy-orders-token`; the ntfy web app is at
`https://<domain>/ntfy/`.

> The `uptime` topic is deliberately the one anonymous-**write** topic: free
> probers cannot send auth headers, and an outage alert carries only a service
> name — never an order, a phone number, or customer data (DR-3). Publishing to
> `orders` and reading any topic still require the token.

## 2. On-box alerts (already armed by Story 4.2)

`deploy/grafana/provisioning/alerting/alert-rules.yaml` notifies the one
`dalfk-alerts` contact point (ntfy webhook **and** email) for:

- `dalfk-error-rate` — 5xx share above 5% for five minutes;
- `dalfk-latency-p95` — p95 above 1 s for ten minutes;
- `dalfk-backup-stale` — no successful backup for 36 h (Story 4.3's gauge);
- `dalfk-ingest-failures` — failed media jobs.

Confirm the contact point in Grafana (Alerting → Contact points) after a
redeploy; the ntfy token and email receiver are rendered by the `stack` role.

## 3. Standing production checks (host cron)

The `checks` Ansible role installs `/srv/dalfk/checks.sh` beside
`/srv/dalfk/backup.sh` and writes `/etc/cron.d/dalfk-checks`:

| Cadence | Cron | What it proves | Report |
| --- | --- | --- | --- |
| Weekly production Lighthouse | Monday 04:00 | Home, catalog and the first published book pages: mobile performance ≥ 90, LCP ≤ 2.5 s, ≤ 1 MB (NFR-1/2/3) | `/var/lib/dalfk/reports/lighthouse-*.json` |
| Post-renewal TLS scan | daily 04:30, fires only when Caddy logged `certificate obtained`/`renewed` | External SSL Labs-class grade **A or better** (NFR-9) | `/var/lib/dalfk/reports/tls-*.json` |
| pdf.js pin review | 1st of the month, 05:00 | The `2.16.x` pin still matches the NFR-15 device floor; any bump needs the reference-device pass | `/var/lib/dalfk/reports/pin-review-*.json` |
| External uptime report | monthly, owner | NFR-6 ≥ 99.5% for the month | evidence table below |

Logs: `/var/log/dalfk/checks.log`.

Manual runs (on the droplet):

```bash
/srv/dalfk/checks.sh lighthouse
DALFK_TLS_FORCE=1 /srv/dalfk/checks.sh tls   # scan without waiting for renewal
/srv/dalfk/checks.sh pin-review
ls -lh /var/lib/dalfk/reports/
```

The weekly Lighthouse capture calls **PageSpeed Insights** (Google's hosted
Lighthouse, mobile strategy) from the app container — the same budgets as the
Story-1.11 CI gate, without running a browser on the 1 GB droplet. Set
`DALFK_PSI_API_KEY` in `provision.env` if the shared anonymous quota ever
throttles.

The TLS scan is intentionally tied to Caddy's renewal event (daily log watch)
instead of blindly scanning every day: certificates renew roughly every 60 days,
and an external grade only changes when the served chain does. `DALFK_TLS_FORCE=1`
overrides the watcher.

The pdf.js tickler reads the pin from `apps/web/package.json` at deploy time, so
it can never review a stale hand-copied number. It is advisory: bumping the
2.16.x line is a device decision, recorded by the NFR-15 reference-device pass.

## 4. Monthly evidence — NFR-6 ≥ 99.5%

On the first working day of each month:

1. Export the previous calendar month from the external prober (CSV/PDF).
2. Record the monthly uptime and incident minutes below.
3. Attach the export to the launch/ops evidence folder (Story 4.6's checklist).
4. If uptime is below 99.5%, keep the month as a **failure**: list the incidents,
   their duration, and the fix before the next month closes.

| Month | Uptime % | Incidents / downtime | NFR-6 ≥ 99.5% | Evidence |
| --- | --- | --- | --- | --- |
| _YYYY-MM_ | _e.g. 99.97_ | _e.g. 1 × 13 min (builder OOM, fixed)_ | ✅ / ❌ | _export path_ |

The external monitor's monthly report is the evidence — not a dashboard
screenshot and not the on-box plane, which cannot observe its own host dying.

## 5. When a check fails

| Symptom | First move |
| --- | --- |
| External prober emails/ntfy says down | `ssh` may be down too; check the DO console, then `docker compose ps` on the droplet |
| Weekly Lighthouse below 90 / LCP above 2.5 s | open the JSON report, compare with the Story-1.11 gate; the builder or a heavy page is the usual cause |
| TLS grade below A | `openssl s_client -connect <domain>:443 -servername <domain>`; check the Caddy certificate chain and renewal logs |
| pdf.js review reports a newer 2.16.x/3.x | schedule the NFR-15 reference-device pass; do not bump on the report alone |
| No on-box alert when the app fails | verify Grafana contact points and the ntfy `orders` token |

**بالعربية:** راقب من الخارج والداخل معًا. الخارجي يرى سقوط الخادم، والداخلي يرى
أخطاء التطبيق. لا تُغلق الشهر دون تصدير تقرير الجهوزية وإثبات نسبة 99.5% أو
أكثر؛ وإن انخفضت، سجّل الأعطال ومدّتها والإصلاح قبل الشهر التالي.
