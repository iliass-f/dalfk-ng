#!/usr/bin/env bash
# Pre-launch load gates (Story 4.5) — run from a repository checkout against
# the production-shaped stack (a rehearsal droplet or local Compose stack).
#
#   LOADTEST_BASE_URL=https://rehearsal.example ./deploy/scripts/loadtest.sh pages
#   LOADTEST_BASE_URL=https://rehearsal.example ./deploy/scripts/loadtest.sh search
#   LOADTEST_BASE_URL=https://rehearsal.example \
#   LOADTEST_TRIGGER_COMMAND='ssh root@<ip> /srv/dalfk/loadtest-trigger.sh' \
#   LOADTEST_OOM_COMMAND='ssh root@<ip> /srv/dalfk/loadtest-oom.sh' \
#     ./deploy/scripts/loadtest.sh coincidence
#
# Gates (attached to the Story-4.6 launch checklist as PASS/FAIL):
#   pages        p95 <= 200 ms at 100 concurrent users (NFR-4)
#   search       p95 <= 1 s at 100 concurrent users (NFR-5)
#   coincidence  pages stay <= 200 ms while a large-summary ingest and a full
#                Node rebuild run together, with zero OOM kills; otherwise the
#                pre-authorized 2 GB vertical bump fires at the flip gate.
#
# Reports land in deploy/loadtest-reports/ (git-ignored) as JSON + Markdown.
# Exit 0 = every gate passed; exit 1 = a launch-gate failure.

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BASE_URL="${LOADTEST_BASE_URL:-}"
CONCURRENCY="${LOADTEST_CONCURRENCY:-100}"
DURATION="${LOADTEST_DURATION:-30}"
COINCIDENCE_DURATION="${LOADTEST_COINCIDENCE_DURATION:-120}"
REPORT_DIR="${LOADTEST_REPORT_DIR:-$ROOT/deploy/loadtest-reports}"

if [ -z "$BASE_URL" ] && [ "${1:-}" != "help" ]; then
  echo "[loadtest] set LOADTEST_BASE_URL to the rehearsal/production origin" >&2
  exit 2
fi

stamp() { date -u +%Y%m%dT%H%M%SZ; }
log() { printf '[loadtest %s] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }

run_scenario() {
  local scenario="$1"
  shift
  install -d -m 0755 "$REPORT_DIR"
  local base="$REPORT_DIR/loadtest-$scenario-$(stamp)"
  log "running $scenario at $BASE_URL (concurrency $CONCURRENCY)"
  (
    cd "$ROOT/server" &&
      uv run --no-sync python -m app.loadtest "$scenario" \
        --base-url "$BASE_URL" \
        --concurrency "$CONCURRENCY" \
        --duration "$DURATION" \
        --json-out "$base.json" \
        --markdown-out "$base.md" \
        "$@"
  )
  local status=$?
  log "report: $base.json / $base.md"
  return "$status"
}

pages() { run_scenario pages; }

search() { run_scenario search; }

coincidence() {
  : "${LOADTEST_TRIGGER_COMMAND:?set LOADTEST_TRIGGER_COMMAND for the coincidence test}"
  : "${LOADTEST_OOM_COMMAND:?set LOADTEST_OOM_COMMAND to count OOM-killed containers}"
  local previous="$DURATION"
  DURATION="$COINCIDENCE_DURATION"
  run_scenario coincidence \
    --trigger-command "$LOADTEST_TRIGGER_COMMAND" \
    --oom-command "$LOADTEST_OOM_COMMAND"
  local status=$?
  DURATION="$previous"
  return "$status"
}

usage() {
  sed -n '2,30p' "$0" | sed 's/^# \{0,1\}//'
}

case "${1:-}" in
  pages) pages ;;
  search) search ;;
  coincidence) coincidence ;;
  all)
    status=0
    pages || status=$?
    search || status=$?
    if [ -n "${LOADTEST_TRIGGER_COMMAND:-}" ] && [ -n "${LOADTEST_OOM_COMMAND:-}" ]; then
      coincidence || status=$?
    else
      log "coincidence skipped: LOADTEST_TRIGGER_COMMAND/LOADTEST_OOM_COMMAND unset"
    fi
    exit "$status"
    ;;
  help | "") usage ;;
  *) usage; exit 2 ;;
esac
