#!/usr/bin/env bash
# Story 4.5 coincidence trigger — run ON the rehearsal droplet.
#
# Enqueues a large summary scan through the real ingest pipeline and appends a
# change-log row, then waits for the builder's full Node rebuild. The caller
# (deploy/scripts/loadtest.sh coincidence) runs the page load concurrently and
# separately counts OOM-killed containers after the fact.
#
# Prints one JSON object as its last line:
#   {"ingestCompleted": true, "rebuildCompleted": true, "pages": 200}
#
# Environment:
#   COMPOSE_FILE            default /srv/dalfk/compose.yaml
#   LOADTEST_PAGES          default 17 (largest actual catalog summary)
#   LOADTEST_BUILD_TIMEOUT  default 600 seconds

set -uo pipefail

COMPOSE_FILE="${COMPOSE_FILE:-/srv/dalfk/compose.yaml}"
PAGES="${LOADTEST_PAGES:-17}"
BUILD_TIMEOUT="${LOADTEST_BUILD_TIMEOUT:-600}"

compose() { docker compose -f "$COMPOSE_FILE" "$@"; }
log() { printf '[loadtest-trigger %s] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*" >&2; }

since="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
log "enqueueing a ${PAGES}-page summary ingest and the rebuild trigger"
fixture_output="$(compose exec -T app uv run --no-sync python -m app.loadtest_fixture --pages "$PAGES")"
fixture_status=$?
printf '%s\n' "$fixture_output" >&2

if [ "$fixture_status" -ne 0 ]; then
  log "fixture failed (exit $fixture_status); no rebuild is expected"
  printf '{"ingestCompleted": false, "rebuildCompleted": false, "pages": %s}\n' "$PAGES"
  exit 1
fi

# Only builds that complete after the ingest finishes count as the rebuild
# under test (the builder defers while ingestActive).
since="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

ingest="false"
if printf '%s' "$fixture_output" | grep -q '"ingestCompleted": true'; then
  ingest="true"
fi

rebuild="false"
deadline=$(( $(date +%s) + BUILD_TIMEOUT ))
while [ "$(date +%s)" -lt "$deadline" ]; do
  if compose logs --since "$since" builder 2>/dev/null | grep -q 'build:done'; then
    rebuild="true"
    break
  fi
  sleep 5
done

log "ingest=$ingest rebuild=$rebuild"
printf '{"ingestCompleted": %s, "rebuildCompleted": %s, "pages": %s}\n' \
  "$ingest" "$rebuild" "$PAGES"

if [ "$fixture_status" -ne 0 ] || [ "$ingest" != "true" ] || [ "$rebuild" != "true" ]; then
  exit 1
fi
