#!/usr/bin/env bash
# Dar Al Afak backup cadence (Story 4.3).
#
# The host's cron calls this wrapper — never a raw copy of the live database:
#
#   daily   create the archive through SQLite's online backup API, rotate the
#           local window, then copy it to the shop's OneDrive with rclone and
#           age old off-site copies out (DR-3's deletion-propagation window).
#   verify  restore the latest local archive in a scratch directory, reconcile
#           record counts and open five random summary PDFs (NFR-7).
#   status  print the recorded status the owner's admin screen reads.
#
#   ./backup.sh daily            # 02:30 daily (installed by Ansible cron)
#   ./backup.sh verify           # 03:00 every Sunday
#   ./backup.sh status
#
# Environment:
#   COMPOSE_FILE                        default /srv/dalfk/compose.yaml
#   DALFK_BACKUP_HOST_DIR               default /srv/dalfk/backups (the bind
#                                       mounted at /backups in the app)
#   DALFK_RCLONE_REMOTE                 rclone destination, e.g.
#                                       onedrive:dalfk-backups (empty = skip)
#   DALFK_BACKUP_OFFSITE_RETENTION_DAYS default 30
#   DALFK_BACKUP_ENV                    optional env file, default
#                                       /etc/dalfk/backup.env
#
# The database copy runs *inside* the app container (`python -m app.backup run`)
# so it sees /data and /media exactly as the app does. A failed run exits
# non-zero so cron's log — and the admin status screen — cannot miss it.

set -uo pipefail
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
COMPOSE_FILE="${COMPOSE_FILE:-/srv/dalfk/compose.yaml}"
BACKUP_HOST_DIR="${DALFK_BACKUP_HOST_DIR:-/srv/dalfk/backups}"
RCLONE_REMOTE="${DALFK_RCLONE_REMOTE:-}"
OFFSITE_RETENTION_DAYS="${DALFK_BACKUP_OFFSITE_RETENTION_DAYS:-30}"
ENV_FILE="${DALFK_BACKUP_ENV:-/etc/dalfk/backup.env}"

if [ -f "$ENV_FILE" ]; then
  # shellcheck disable=SC1090
  . "$ENV_FILE"
  # The file is the owner-editable source; re-read after sourcing so a value
  # written there (Ansible does) is not shadowed by the pre-source default.
  RCLONE_REMOTE="${DALFK_RCLONE_REMOTE:-$RCLONE_REMOTE}"
  OFFSITE_RETENTION_DAYS="${DALFK_BACKUP_OFFSITE_RETENTION_DAYS:-$OFFSITE_RETENTION_DAYS}"
fi

log() { printf '[backup %s] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }

compose() { docker compose -f "$COMPOSE_FILE" "$@"; }

in_app() { compose exec -T app uv run --no-sync python -m app.backup "$@"; }

sync_offsite() {
  if [ -z "$RCLONE_REMOTE" ]; then
    log "DALFK_RCLONE_REMOTE is unset; the off-site copy is skipped"
    in_app mark-offsite --failed \
      --message "لم تُضبط وجهة OneDrive بعد. راجع دليل التشغيل ثم أعد التشغيل." \
      >/dev/null 2>&1 || true
    return 0
  fi
  if ! command -v rclone >/dev/null 2>&1; then
    log "rclone is not installed; the off-site copy failed"
    in_app mark-offsite --failed \
      --message "تعذّر رفع النسخة الاحتياطية إلى OneDrive. أداة rclone غير مثبتة على الخادم."
    return 1
  fi

  log "copying $BACKUP_HOST_DIR to $RCLONE_REMOTE"
  if ! rclone copy "$BACKUP_HOST_DIR" "$RCLONE_REMOTE" \
      --stats-one-line --log-level ERROR; then
    log "rclone copy failed"
    in_app mark-offsite --failed \
      --message "تعذّر رفع النسخة الاحتياطية إلى OneDrive. تحقّق من الاتصال ثم أعد المحاولة."
    return 1
  fi

  # `copy` keeps a longer off-site history than the local rotation; the
  # age-based delete is what makes DR-3's deletion duty true. Without this,
  # either old customer records live forever or `sync` deletes them at once.
  if ! rclone delete "$RCLONE_REMOTE" \
      --min-age "${OFFSITE_RETENTION_DAYS}d" --log-level ERROR; then
    log "rclone delete of expired off-site copies failed"
    in_app mark-offsite --failed \
      --message "رُفعت النسخة إلى OneDrive لكن تعذّر حذف النسخ المنتهية. راجع إعداد rclone."
    return 1
  fi

  in_app mark-offsite --ok
  log "off-site copy complete (retention ${OFFSITE_RETENTION_DAYS} days)"
}

daily() {
  log "creating the daily archive"
  if ! in_app run; then
    log "backup failed; the status screen records the Arabic failure"
    return 1
  fi
  sync_offsite || return $?
  log "daily backup finished"
}

verify() {
  log "running the weekly restore test"
  # Exits 1 when the restore test honestly fails; cron captures the result and
  # the same report is already on the owner's screen.
  compose exec -T app uv run --no-sync python -m app.backup verify
}

status() { in_app status; }

usage() {
  sed -n '2,38p' "$0" | sed 's/^# \{0,1\}//'
}

command="${1:-}"
case "$command" in
  daily) daily ;;
  verify) verify ;;
  status) status ;;
  *) usage; exit 2 ;;
esac
