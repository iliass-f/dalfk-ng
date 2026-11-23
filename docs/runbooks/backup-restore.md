# النسخ الاحتياطي والاستعادة — Backup & Restore Runbook

Story 4.3 / SC-4 / NFR-7 / NFR-13. The owner runs every step below; no
developer is involved. Once the deployment is up, all of this is already
armed — this page is the proof and the disaster procedure.

## What runs by itself

| When | What | Where |
| --- | --- | --- |
| Daily, 02:30 (Africa/Casablanca) | One archive: SQLite through the **online backup API** + the media library, local rotation keeps the **7** newest daily archives | `/srv/dalfk/backups/backup-*.tar.gz` |
| Straight after the daily archive | `rclone copy` to the shop's own **OneDrive**, then `rclone delete --min-age 30d` — the off-site window is **30** days | `DALFK_RCLONE_REMOTE` |
| Weekly, Sunday 03:00 | **restore test**: unpack the latest archive, reconcile record counts, open 5 random summary PDFs and record the result (NFR-7) | admin → «النسخ الاحتياطي» |
| Continuous | The Grafana stale-backup rule pages ntfy/email if no success lands for 36 hours | Grafana |

Ansible writes `/etc/cron.d/dalfk-backup`; the log is
`/var/log/dalfk/backup.log`. Both scripts live in the repo
(`deploy/scripts/backup.sh`, `deploy/scripts/restore.sh`) and on the server at
`/srv/dalfk/backup.sh` and `/srv/dalfk/restore.sh`.

Why the online API matters: a raw copy (`cp`) of a live SQLite database can
miss committed pages still in the `-wal` file. `python -m app.backup run` asks
SQLite for a consistent snapshot while the shop keeps selling.

## One-time: connect OneDrive

On the droplet, as root:

```bash
rclone config          # n) new remote → name: onedrive → type: onedrive
                       # complete the OAuth prompt in your browser
rclone lsd onedrive:   # must list the shop's OneDrive
```

Then set the destination in `provision.env` (or `/etc/dalfk/backup.env`) and
redeploy, or edit the file directly:

```bash
DALFK_RCLONE_REMOTE=onedrive:dalfk-backups
```

Until this is set, the local backup still runs; only the off-site leg is
skipped and the admin screen reports it. **A backup that never leaves the
server is one droplet failure away from gone — connect OneDrive the same week
the site goes live.**

## The owner's screen

Sign in to `/admin/` → «النسخ الاحتياطي». It answers, in Arabic:

- آخر نسخة ناجحة (last successful backup) and its time;
- التشغيل القادم (next scheduled run);
- آخر اختبار استعادة (last restore test) — counts reconciled and how many
  summary PDFs opened;
- any failure, including the rclone/OneDrive leg.

The same status file (`/srv/dalfk/backups/status.json`) feeds Grafana's
`dalfk_backup_last_success_timestamp_seconds` metric.

## Manual checks

```bash
/srv/dalfk/backup.sh status      # last backup, next run, last restore test
/srv/dalfk/backup.sh daily       # run one now (also rclone)
/srv/dalfk/backup.sh verify      # run the weekly restore test now
ls -lh /srv/dalfk/backups/
tail -n 100 /var/log/dalfk/backup.log
```

## Disaster: one-command restore

Pick the newest healthy archive (the status screen names it, or `ls -lh`).
Then, on the droplet:

```bash
/srv/dalfk/restore.sh /srv/dalfk/backups/backup-20261123T013000Z.tar.gz
```

The command stops `app` and `builder`, restores the database and the media
library, starts serving again and waits for `/api/health`. It refuses to run
without an archive and prints the Arabic failure sentence if anything is
wrong. To fetch an older copy from OneDrive first:

```bash
rclone copy onedrive:dalfk-backups/backup-20260101T013000Z.tar.gz /srv/dalfk/backups/
/srv/dalfk/restore.sh /srv/dalfk/backups/backup-20260101T013000Z.tar.gz
```

Afterwards open the site, sign in, and confirm the catalog and a book page.
The restore test is the rehearsal; this command is the real thing.

## Deletion and retention (Law 09-08 / DR-3)

Customer identifiers deleted from the live database vanish from every future
archive immediately. Older archives age out locally after **7** days and in
OneDrive after **30** days, which is when the deletion has fully propagated.
Backups are never browsed or queried as customer records — only restored whole
after a disaster. See Story 5.9 for the dedicated deletion procedure.

## When a check fails

| Symptom | First move |
| --- | --- |
| Admin screen: «تعذّر إنشاء النسخة الاحتياطية» | `df -h` — free space; `tail /var/log/dalfk/backup.log` |
| Admin screen: OneDrive failure | `rclone lsd onedrive:` — reconnect with `rclone config` |
| Restore test failed | `backup.sh verify` by hand; if the newest archive is corrupt, the previous day's still exists |
| No backup for 36h | Grafana pages ntfy/email; run `backup.sh daily` and read the log |

Everything above is recorded in Arabic on the owner's screen; nothing here
requires reading a stack trace.
