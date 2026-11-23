#!/usr/bin/env bash
# One-command owner recovery from the server (Story 2.7 / NFR-13 / SC-4).
#
#   ./deploy/scripts/reset_owner.sh --name owner --disable-totp
#
# Runs the documented CLI inside the running app container. It resets the
# owner's Argon2id password, unlocks the account, clears any pending magic
# link, and can remove TOTP so the password alone works until re-enrollment.
# Override COMPOSE_FILE for the production compose file.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
COMPOSE_FILE="${COMPOSE_FILE:-$ROOT/deploy/compose.dev.yaml}"

cd "$ROOT"
exec docker compose -f "$COMPOSE_FILE" exec app \
  uv run --no-sync python -m app.reset_owner "$@"
