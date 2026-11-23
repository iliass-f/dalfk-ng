#!/usr/bin/env bash
# Compose-smoke: the blocking gate that runs the real stack, through Caddy.
#
# This script exists because three bugs of one class passed a green CI while
# broken behind the proxy — each self-consistent against its own generator:
#
#   1. the Docker pair   — the multi-stage image/build pair that only failed at
#                          runtime (not in the typechecked source tree);
#   2. the 301 pattern   — legacy URLs mapped with /books/{id}/ when the live
#                          legacy site served /book/{id};
#   3. the CSP block     — script-src 'self' silently killed RR7's inline
#                          hydration on every public page while the static-
#                          volume Playwright gates stayed green.
#
# The lesson made mechanical: boot the REAL Compose stack (Caddy + app +
# builder) against a fresh seeded volume, then run the Story-1.12 hydration
# probe through Caddy. A proxy regression fails this script and CI.
#
#   ./deploy/scripts/compose-smoke.sh
#
# Environment:
#   SMOKE_HTTPS_PORT             host port for Caddy (default 9443)
#   SMOKE_HTTP_PORT              host HTTP port (default 9080)
#   SMOKE_PROJECT                isolated Compose project (default dalfk-ng-smoke)
#   SMOKE_BUDGET_SECONDS         measured smoke budget (default 300)
#   SMOKE_SKIP_BUILD=1           use images already built (skip the build)
#   SMOKE_HEALTH_TIMEOUT_SECONDS default 180
#   SMOKE_BUILD_TIMEOUT_SECONDS  builder wait budget (default 240)
#   SMOKE_EVIDENCE_DIR           keep probe evidence + summary there
#
# The script is repeatable: it removes its own project volumes first and its
# cleanup trap tears the stack down. It never rewrites an existing root .env;
# when none exists it creates one from .env.example with fresh secrets and
# removes it on exit.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
COMPOSE_FILE="${COMPOSE_FILE:-$ROOT/deploy/compose.dev.yaml}"
PROJECT="${SMOKE_PROJECT:-dalfk-ng-smoke}"
HTTPS_PORT="${SMOKE_HTTPS_PORT:-9443}"
HTTP_PORT="${SMOKE_HTTP_PORT:-9080}"
BUDGET="${SMOKE_BUDGET_SECONDS:-300}"
SKIP_BUILD="${SMOKE_SKIP_BUILD:-0}"
HEALTH_TIMEOUT="${SMOKE_HEALTH_TIMEOUT_SECONDS:-180}"
BUILD_TIMEOUT="${SMOKE_BUILD_TIMEOUT_SECONDS:-240}"
BASE_URL="https://localhost:${HTTPS_PORT}"
ENV_FILE="$ROOT/.env"
ENV_CREATED=0
RESULT="failed"
BUILD_SECONDS=0
SMOKE_SECONDS=0
SMOKE_START=0
WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/dalfk-compose-smoke.XXXXXX")"
EVIDENCE_DIR="${SMOKE_EVIDENCE_DIR:-$WORK_DIR}"
mkdir -p "$EVIDENCE_DIR"

log() { printf '[compose-smoke] %s\n' "$*"; }

# Step timings make a budget failure diagnosable (the run is normally ~20 s;
# a slow Docker daemon should name the phase that stalled, not just the total).
step() { log "$* [t+$(( $(date +%s) - SMOKE_START ))s]"; }

compose() {
  docker compose \
    --project-name "$PROJECT" \
    --env-file "$ENV_FILE" \
    -f "$COMPOSE_FILE" \
    "$@"
}

random_hex() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex "$1"
  else
    python3 -c 'import secrets, sys; print(secrets.token_hex(int(sys.argv[1])))' "$1"
  fi
}

write_summary() {
  local result="$1"
  mkdir -p "$EVIDENCE_DIR"
  python3 - "$EVIDENCE_DIR/summary.json" "$result" "$BUILD_SECONDS" \
    "$SMOKE_SECONDS" "$BUDGET" "$BASE_URL" <<'PY'
import json
import sys
from datetime import datetime, timezone

path, result, build, smoke, budget, base_url = sys.argv[1:7]
payload = {
    "result": result,
    "at": datetime.now(timezone.utc).isoformat(),
    "baseUrl": base_url,
    "imageBuildSeconds": int(build),
    "smokeSeconds": int(smoke),
    "budgetSeconds": int(budget),
}
open(path, "w", encoding="utf-8").write(json.dumps(payload, ensure_ascii=False) + "\n")
PY
}

cleanup() {
  local status=$?
  set +e
  if [ -f "$ENV_FILE" ] && docker compose version >/dev/null 2>&1; then
    compose down -v --remove-orphans >/dev/null 2>&1
  fi
  if [ "$ENV_CREATED" -eq 1 ]; then
    rm -f "$ENV_FILE"
  fi
  if [ "$RESULT" = "passed" ]; then
    rm -rf "$WORK_DIR"
  else
    log "failure artifacts kept in $EVIDENCE_DIR"
  fi
  exit "$status"
}
trap cleanup EXIT

fail() {
  RESULT="failed"
  if [ "$SMOKE_START" -gt 0 ]; then
    SMOKE_SECONDS=$(( $(date +%s) - SMOKE_START ))
  fi
  write_summary "$RESULT" || true
  log "FAILED: $*"
  log "compose status:"
  compose ps 2>/dev/null || true
  log "stack logs (including Caddy and the builder):"
  compose logs --no-color 2>/dev/null || true
  exit 1
}

ensure_env_file() {
  if [ -f "$ENV_FILE" ]; then
    log "using existing $ENV_FILE (never rewritten)"
    return 0
  fi
  log "creating a temporary $ENV_FILE from .env.example"
  local secret token origin
  secret="$(random_hex 32)"
  token="$(random_hex 16)"
  origin="$BASE_URL"
  python3 - "$ROOT/.env.example" "$ENV_FILE" "$secret" "$token" "$origin" <<'PY'
import sys

source, destination, secret, token, origin = sys.argv[1:6]
replacements = {
    "DALFK_SECRET_KEY": secret,
    "DALFK_INTERNAL_API_TOKEN": token,
    "DALFK_PUBLIC_ORIGIN": origin,
    "DALFK_OTEL_ENABLED": "false",
}
lines = []
for line in open(source, encoding="utf-8").read().splitlines():
    key = line.split("=", 1)[0] if "=" in line else ""
    lines.append(f"{key}={replacements[key]}" if key in replacements else line)
open(destination, "w", encoding="utf-8").write("\n".join(lines) + "\n")
PY
  ENV_CREATED=1
}

wait_for_http() {
  local waited=0
  while [ "$waited" -lt "$HEALTH_TIMEOUT" ]; do
    if curl -skf "$BASE_URL/api/health" >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
    waited=$((waited + 2))
  done
  return 1
}

wait_for_build() {
  local waited=0 logs
  while [ "$waited" -lt "$BUILD_TIMEOUT" ]; do
    logs="$(compose logs --no-color builder 2>/dev/null || true)"
    if printf '%s' "$logs" | grep -q '"event":"build:done"'; then
      return 0
    fi
    if printf '%s' "$logs" | grep -q '"event":"build:failed"'; then
      log "the builder reported build:failed"
      return 1
    fi
    sleep 2
    waited=$((waited + 2))
  done
  return 1
}

# Host ports are interpolated by compose, so a running dev stack on 8443 does
# not collide with this smoke.
export SITE_ADDRESS="localhost"
export CADDY_HTTP_PORT="$HTTP_PORT"
export CADDY_HTTPS_PORT="$HTTPS_PORT"
export DALFK_PUBLIC_ORIGIN="$BASE_URL"

BUILD_START="$(date +%s)"
ensure_env_file
if [ "$SKIP_BUILD" = "1" ]; then
  log "SMOKE_SKIP_BUILD=1: using the images already built"
else
  log "building the real stack images"
  compose build
fi
BUILD_SECONDS=$(( $(date +%s) - BUILD_START ))

SMOKE_START="$(date +%s)"
step "removing any previous $PROJECT state"
compose down -v --remove-orphans >/dev/null 2>&1 || true

# Migrate + seed before the app starts: its startup queries the schema (the
# ingest runner recovers interrupted jobs), and the builder must see the
# seeded catalog on its very first prerender. One-off containers share the
# same data/media volumes as the services.
step "migrating and seeding the catalog on a fresh data volume"
compose run --rm --no-deps -T app uv run --no-sync alembic upgrade head
compose run --rm --no-deps -T app uv run --no-sync python -m app.seed
compose run --rm --no-deps -T app uv run --no-sync python -m app.seed_demo_media
# Story 1.17: the About page's pipeline-migrated brand photo, so the seeded
# stack's /about is complete behind Caddy (idempotent).
compose run --rm --no-deps -T app uv run --no-sync python -m migration.import_brand_media --apply
step "catalog seeded"

step "starting Caddy, the app and the builder"
compose up -d
wait_for_http || fail "Caddy did not answer $BASE_URL/api/health within ${HEALTH_TIMEOUT}s"
step "Caddy is answering"
wait_for_build || fail "the builder did not finish a prerender within ${BUILD_TIMEOUT}s"
step "builder prerender complete"

step "running the Story-1.12 hydration probe through Caddy"
PROBE_LOG="$EVIDENCE_DIR/probe.log"
if ! DALFK_PROBE_BASE_URL="$BASE_URL" \
  DALFK_PROBE_EVIDENCE="$EVIDENCE_DIR/probe-evidence.json" \
  node "$ROOT/apps/web/scripts/hydration-probe.mjs" 2>&1 | tee "$PROBE_LOG"; then
  fail "hydration probe failed (console log above; artifacts in $EVIDENCE_DIR)"
fi

SMOKE_SECONDS=$(( $(date +%s) - SMOKE_START ))
RESULT="passed"
write_summary "$RESULT"
log "compose-smoke passed in ${SMOKE_SECONDS}s (budget ${BUDGET}s; image build ${BUILD_SECONDS}s)"
if [ -n "${SMOKE_EVIDENCE_DIR:-}" ]; then
  log "evidence kept in $EVIDENCE_DIR"
fi

if [ "$SMOKE_SECONDS" -gt "$BUDGET" ]; then
  RESULT="failed"
  write_summary "$RESULT"
  log "FAILED: smoke took ${SMOKE_SECONDS}s, over the ${BUDGET}s budget"
  exit 1
fi
