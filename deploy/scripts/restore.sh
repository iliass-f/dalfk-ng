#!/usr/bin/env bash
# Dar Al Afak one-command disaster restore (Story 4.3 / SC-4 / NFR-13).
#
# The owner runs this, with no developer:
#
#   ./restore.sh /srv/dalfk/backups/backup-20261123T013000Z.tar.gz
#   ./restore.sh backup-20261123T013000Z.tar.gz        # latest name is fine
#
# It stops the two services that touch the data, restores the database and the
# media library from the archive through the app's own restore command, starts
# serving again, and waits for the health route. The full bilingual procedure
# (choosing an archive, verifying it first, rclone options) lives in
# docs/runbooks/backup-restore.md.
#
# Environment:
#   COMPOSE_FILE              default /srv/dalfk/compose.yaml
#   DALFK_BACKUP_HOST_DIR     default /srv/dalfk/backups
#   DALFK_PUBLIC_HEALTH_URL   optional external probe; the container health
#                             route is checked even when unset

set -euo pipefail
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

COMPOSE_FILE="${COMPOSE_FILE:-/srv/dalfk/compose.yaml}"
BACKUP_HOST_DIR="${DALFK_BACKUP_HOST_DIR:-/srv/dalfk/backups}"
HEALTH_URL="${DALFK_PUBLIC_HEALTH_URL:-}"

log() { printf '[restore %s] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }

usage() {
  sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'
}

ARCHIVE="${1:-}"
if [ -z "$ARCHIVE" ]; then
  usage
  exit 2
fi

# Accept either a host path or a bare archive name; the container always sees
# the shop's backup directory at /backups.
NAME="$(basename "$ARCHIVE")"
if [ ! -f "$ARCHIVE" ] && [ ! -f "$BACKUP_HOST_DIR/$NAME" ]; then
  log "archive not found: $ARCHIVE"
  exit 2
fi

compose() { docker compose -f "$COMPOSE_FILE" "$@"; }

log "stopping the app and builder"
compose stop app builder

log "restoring database and media from $NAME"
compose run --rm --no-deps -T app \
  uv run --no-sync python -m app.backup restore --archive "/backups/$NAME" --yes

log "starting serving again"
compose up -d app caddy builder

log "waiting for the health route"
healthy=0
for _attempt in $(seq 1 30); do
  if compose exec -T app python -c \
      "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)" \
      >/dev/null 2>&1; then
    healthy=1
    break
  fi
  sleep 2
done

if [ "$healthy" -ne 1 ]; then
  log "the app did not become healthy; check: docker compose -f $COMPOSE_FILE logs app"
  exit 1
fi

if [ -n "$HEALTH_URL" ]; then
  if curl -fsS "$HEALTH_URL" >/dev/null; then
    log "public health route answered"
  else
    log "public health route did not answer: $HEALTH_URL"
    exit 1
  fi
fi

log "restore complete. Review the admin backup screen and the public site."
