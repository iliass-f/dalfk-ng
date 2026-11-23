#!/usr/bin/env bash
# Dar Al Afak cutover runbook (Story 3.4 / FR-14..16 / SC-6).
#
# One checklist, individually re-runnable steps, hard-stop on the first failure:
#
#   baseline  -> Search Console export captured on the legacy site
#   freeze    -> admin writes locked (read-only lookups still work)
#   migrate   -> alembic upgrade head
#   import    -> final catalog import (Story 3.1) with reconciliation
#   media     -> final media migration (Story 3.2) through the watermark pipeline
#   redirects -> generate + validate + activate the 301 map (Story 3.3)
#   dns       -> recorded manual DNS flip confirmation
#   crawl     -> post-cutover 301 crawl of the full legacy URL set
#   unfreeze  -> release the admin freeze and write the evidence bundle
#
#   ./cutover.sh run                 # full cutover (stops at first failure)
#   ./cutover.sh step import         # re-run one step
#   ./cutover.sh status              # checklist state
#   ./cutover.sh unfreeze            # release the freeze manually
#
# Environment (see deploy/scripts/cutover-checklist.md for the full list):
#   CUTOVER_MODE=host|docker  (default docker; host for rehearsal)
#   DALFK_DUMP, DALFK_LEGACY_MEDIA, DALFK_LEGACY_URLS
#   CUTOVER_BASELINE_FILE, CUTOVER_ALLOW_MANUAL_BASELINE=1
#   CUTOVER_DNS_CONFIRMED=1, CUTOVER_BASE_URL
#   CUTOVER_STATE_DIR, CUTOVER_EVIDENCE_DIR, COMPOSE_FILE
#   CUTOVER_REDIRECTS_JSON, CUTOVER_REDIRECTS_CADDY (rehearsal overrides)
#
# A failed step stops the run, records the failure, releases the admin freeze,
# and keeps every prior step's evidence in place. Nothing continues silently.

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
MODE="${CUTOVER_MODE:-docker}"
COMPOSE_FILE="${COMPOSE_FILE:-$ROOT/deploy/compose.dev.yaml}"
DUMP="${DALFK_DUMP:-$ROOT/legacy_backup/daralafak_2026_11_22_21_35_27.sql}"
LEGACY_MEDIA="${DALFK_LEGACY_MEDIA:-$ROOT/legacy_backup/media}"
LEGACY_URLS="${DALFK_LEGACY_URLS:-}"
BASELINE_FILE="${CUTOVER_BASELINE_FILE:-}"
BASE_URL="${CUTOVER_BASE_URL:-}"
STATE_DIR="${CUTOVER_STATE_DIR:-$ROOT/deploy/cutover-state}"
EVIDENCE_DIR="${CUTOVER_EVIDENCE_DIR:-$ROOT/deploy/cutover-evidence/$(date -u +%Y%m%dT%H%M%SZ)}"
WORK_DIR="$STATE_DIR/work"
REDIRECTS_JSON="${CUTOVER_REDIRECTS_JSON:-$ROOT/deploy/redirects/legacy-301.json}"
REDIRECTS_CADDY="${CUTOVER_REDIRECTS_CADDY:-$ROOT/deploy/redirects/legacy-301.caddy}"
STEPS=(baseline freeze migrate import media redirects dns crawl unfreeze)
RESULT="in-progress"

log() { printf '[cutover] %s\n' "$*"; }

now_utc() { date -u +%Y-%m-%dT%H:%M:%SZ; }

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}';
  else shasum -a 256 "$1" | awk '{print $1}'; fi
}

write_state() {
  local step="$1" status="$2" reason="${3:-}"
  mkdir -p "$STATE_DIR"
  python3 - "$STATE_DIR/$step.state" "$step" "$status" "$reason" <<'PY'
import json, sys
from datetime import datetime, timezone
path, step, status, reason = sys.argv[1:5]
payload = {
    "step": step,
    "status": status,
    "at": datetime.now(timezone.utc).isoformat(),
    "reason": reason,
}
open(path, "w", encoding="utf-8").write(json.dumps(payload, ensure_ascii=False) + "\n")
PY
}

read_status() {
  local step="$1"
  if [ -f "$STATE_DIR/$step.state" ]; then
    python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["status"])' \
      "$STATE_DIR/$step.state"
  else
    printf 'pending'
  fi
}

run_module() {
  local module="$1"; shift
  if [ "$MODE" = "host" ]; then
    ( cd "$ROOT/server" && uv run python -m "$module" "$@" )
  else
    ( cd "$ROOT" && docker compose -f "$COMPOSE_FILE" exec app \
        uv run --no-sync python -m "$module" "$@" )
  fi
}

run_alembic() {
  if [ "$MODE" = "host" ]; then
    ( cd "$ROOT/server" && uv run alembic upgrade head )
  else
    ( cd "$ROOT" && docker compose -f "$COMPOSE_FILE" exec app \
        uv run --no-sync alembic upgrade head )
  fi
}

reload_server() {
  if [ "$MODE" = "host" ]; then
    log "host rehearsal: 301 artifacts regenerated; no Caddy to reload"
  else
    log "reloading Caddy with the new 301 map"
    ( cd "$ROOT" && docker compose -f "$COMPOSE_FILE" restart caddy )
  fi
}

assert_report() {
  local file="$1" check="$2" label="$3"
  [ -f "$file" ] || { log "missing $label report: $file"; return 2; }
  python3 - "$file" "$check" <<'PY'
import json, sys
report = json.load(open(sys.argv[1], encoding="utf-8"))
check = sys.argv[2]
if check == "reconciliation":
    ok = all(item.get("ok") for item in report.get("reconciliation", {}).values())
    detail = report.get("reconciliation")
elif check == "media":
    ok = all(item.get("ok") for item in report.get("reconciliation", {}).values())
    ok = ok and report.get("nfr8", {}).get("summaryMedianOk") in (None, True)
    audit = report.get("nfr8", {}).get("audit") or {}
    ok = ok and int(audit.get("missing", 0)) == 0
    detail = {"reconciliation": report.get("reconciliation"), "nfr8": report.get("nfr8")}
elif check == "map":
    ok = bool(report.get("validation", {}).get("ok"))
    detail = report.get("validation")
elif check == "crawl":
    ok = bool(report.get("crawl", {}).get("ok"))
    detail = report.get("crawl")
else:
    ok, detail = False, "unknown check"
if not ok:
    print(json.dumps(detail, ensure_ascii=False, indent=2), file=sys.stderr)
sys.exit(0 if ok else 1)
PY
}

release_freeze() {
  log "releasing the admin freeze (best effort)"
  run_module app.admin_freeze off >/dev/null 2>&1 || true
}

step_baseline() {
  mkdir -p "$WORK_DIR"
  if [ -n "$BASELINE_FILE" ] && [ -f "$BASELINE_FILE" ]; then
    printf 'source=%s\nsha256=%s\ncapturedAt=%s\n' \
      "$BASELINE_FILE" "$(sha256 "$BASELINE_FILE")" "$(now_utc)" \
      > "$WORK_DIR/baseline.txt"
    log "Search Console baseline captured: $BASELINE_FILE"
  elif [ "${CUTOVER_ALLOW_MANUAL_BASELINE:-0}" = "1" ]; then
    printf 'source=operator-confirmed\ncapturedAt=%s\n' "$(now_utc)" \
      > "$WORK_DIR/baseline.txt"
    log "baseline recorded as operator-confirmed (rehearsal)"
  else
    log "no baseline export: set CUTOVER_BASELINE_FILE (or allow the rehearsal bypass)"
    return 2
  fi
}

step_freeze() {
  run_module app.admin_freeze on --reason "cutover $(now_utc)" \
    > "$WORK_DIR/freeze.json"
  grep -q '"frozen": true' "$WORK_DIR/freeze.json"
  log "admin writes frozen"
}

step_migrate() {
  run_alembic
}

step_import() {
  run_module migration.import_legacy --dump "$DUMP" --apply \
    --report "$WORK_DIR/import.json"
  assert_report "$WORK_DIR/import.json" reconciliation "catalog import"
  log "final catalog import reconciled"
}

step_media() {
  run_module migration.import_media --dump "$DUMP" \
    --legacy-media "$LEGACY_MEDIA" --apply --report "$WORK_DIR/media.json"
  assert_report "$WORK_DIR/media.json" media "media migration"
  # Story 1.17: the About page's legacy books photo enters the same pipeline
  # as the distinct brand_photo kind (seal skipped; provenance recorded).
  run_module migration.import_brand_media --apply --report "$WORK_DIR/brand-media.json"
  log "final media migration reconciled and watermarked; brand photo migrated"
}

step_redirects() {
  local args=(migration.redirects_map --dump "$DUMP"
    --out-json "$REDIRECTS_JSON" --out-caddy "$REDIRECTS_CADDY"
    --validate --report "$WORK_DIR/redirects.json")
  if [ -n "$LEGACY_URLS" ]; then args+=(--urls "$LEGACY_URLS"); fi
  run_module "${args[@]}"
  assert_report "$WORK_DIR/redirects.json" map "301 map"
  reload_server
  log "301 map generated, validated and activated"
}

step_dns() {
  if [ "${CUTOVER_DNS_CONFIRMED:-0}" != "1" ]; then
    log "DNS flip is not confirmed: flip DNS, then set CUTOVER_DNS_CONFIRMED=1"
    return 2
  fi
  mkdir -p "$WORK_DIR"
  printf 'confirmedAt=%s\n' "$(now_utc)" > "$WORK_DIR/dns.txt"
  log "DNS flip recorded"
}

step_crawl() {
  if [ -z "$BASE_URL" ]; then
    log "CUTOVER_BASE_URL is required for the post-cutover crawl"
    return 2
  fi
  local args=(migration.redirects_map --dump "$DUMP" --dry-run
    --crawl-base-url "$BASE_URL" --report "$WORK_DIR/crawl.json")
  if [ -n "$LEGACY_URLS" ]; then args+=(--urls "$LEGACY_URLS"); fi
  run_module "${args[@]}"
  assert_report "$WORK_DIR/crawl.json" crawl "301 crawl"
  log "post-cutover crawl passed (single-hop 301s only)"
}

step_unfreeze() {
  run_module app.admin_freeze off > "$WORK_DIR/unfreeze.json"
  grep -q '"frozen": false' "$WORK_DIR/unfreeze.json"
  log "admin freeze released"
}

collect_evidence() {
  local result="$1"
  mkdir -p "$EVIDENCE_DIR"
  cp -R "$WORK_DIR/." "$EVIDENCE_DIR/" 2>/dev/null || true
  python3 - "$STATE_DIR" "$EVIDENCE_DIR" "$result" <<'PY'
import json, sys
from datetime import datetime, timezone
state_dir, evidence_dir, result = sys.argv[1:4]
summary = {
    "result": result,
    "generatedAt": datetime.now(timezone.utc).isoformat(),
    "steps": {},
    "attachments": {},
}
steps = ["baseline", "freeze", "migrate", "import", "media", "redirects", "dns", "crawl", "unfreeze"]
for step in steps:
    try:
        summary["steps"][step] = json.load(open(f"{state_dir}/{step}.state"))
    except FileNotFoundError:
        summary["steps"][step] = {"step": step, "status": "pending"}
for name in ("import.json", "media.json", "brand-media.json", "redirects.json", "crawl.json", "baseline.txt"):
    try:
        open(f"{evidence_dir}/{name}", "rb").close()
        summary["attachments"][name] = f"{evidence_dir}/{name}"
    except FileNotFoundError:
        pass
open(f"{evidence_dir}/summary.json", "w", encoding="utf-8").write(
    json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
)
PY
  log "evidence bundle: $EVIDENCE_DIR"
}

run_step() {
  local step="$1"
  write_state "$step" "running"
  log "step: $step"
  if ( set -euo pipefail; "step_$step" ); then
    write_state "$step" "ok"
    return 0
  else
    local code=$?
    write_state "$step" "failed" "exit $code"
    log "FAILED at step '$step' (exit $code); later steps are not run"
    release_freeze
    RESULT="failed"
    collect_evidence "failed" || true
    return "$code"
  fi
}

run_all() {
  mkdir -p "$STATE_DIR" "$WORK_DIR"
  for step in "${STEPS[@]}"; do
    run_step "$step" || return $?
  done
  RESULT="passed"
  collect_evidence "passed"
}

print_status() {
  printf '%-10s %s\n' "STEP" "STATUS"
  for step in "${STEPS[@]}"; do
    printf '%-10s %s\n' "$step" "$(read_status "$step")"
  done
  if [ -d "$EVIDENCE_DIR" ]; then log "evidence: $EVIDENCE_DIR"; fi
}

usage() {
  sed -n '2,40p' "$0" | sed 's/^# \{0,1\}//'
}

command="${1:-run}"
case "$command" in
  run) run_all; exit $? ;;
  step)
    step="${2:-}"
    case " ${STEPS[*]} " in
      *" $step "*) run_step "$step"; exit $? ;;
      *) log "unknown step '${step}'"; exit 2 ;;
    esac
    ;;
  unfreeze) run_step unfreeze; exit $? ;;
  status) print_status ;;
  *) usage; exit 2 ;;
esac
