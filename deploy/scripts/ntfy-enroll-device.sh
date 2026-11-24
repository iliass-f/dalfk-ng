#!/usr/bin/env bash
# Enroll one staff device on the ntfy orders topic (Story 5.3).
#
# Staff subscribe with a per-device access token, never a shared password:
# revoking a lost phone leaves every other device working. The token is issued
# by the running ntfy container and written to a 0600 file named after the
# device, then printed once so the person can paste it into the ntfy app.
#
#   ./ntfy-enroll-device.sh chafika-tablet
#   ./ntfy-enroll-device.sh chafika-tablet --rotate   # lost/replaced phone
#
# The topic's ACL (deny-all by default, orders read-write for the `orders`
# user) is provisioned by ntfy-provision.sh; this script only issues tokens.

set -euo pipefail

COMPOSE_FILE="${COMPOSE_FILE:-/srv/dalfk/compose.yaml}"
NTFY_USER="${NTFY_ORDERS_USER:-orders}"
NTFY_TOPIC="${NTFY_ORDERS_TOPIC:-orders}"
TOKEN_DIR="${NTFY_DEVICE_TOKEN_DIR:-/etc/dalfk/ntfy-tokens}"

usage() {
  cat >&2 <<'USAGE'
usage: ntfy-enroll-device.sh <device-label> [--rotate]

  device-label  letters, digits, dash or underscore (1-40 chars), e.g. shop-tablet
  --rotate      issue a fresh token for an already-enrolled device
USAGE
  exit 2
}

LABEL=""
ROTATE=false
for argument in "$@"; do
  case "$argument" in
    --rotate) ROTATE=true ;;
    -h|--help) usage ;;
    -*) usage ;;
    *)
      if [ -n "$LABEL" ]; then usage; fi
      LABEL="$argument"
      ;;
  esac
done
[ -n "$LABEL" ] || usage

# The label becomes a file name: never let one escape the token directory.
if ! [[ "$LABEL" =~ ^[A-Za-z0-9_-]{1,40}$ ]]; then
  echo "device label must match [A-Za-z0-9_-]{1,40}" >&2
  exit 2
fi

compose() {
  docker compose -f "$COMPOSE_FILE" "$@"
}

install -d -m 0750 "$TOKEN_DIR"
TOKEN_FILE="$TOKEN_DIR/$LABEL.token"

if [ -s "$TOKEN_FILE" ] && [ "$ROTATE" != "true" ]; then
  echo "device '$LABEL' is already enrolled at $TOKEN_FILE (use --rotate to reissue)"
  exit 0
fi

# The container may still be booting its auth database; wait, bounded.
ready=false
for _ in $(seq 1 30); do
  if compose exec -T ntfy ntfy user list >/dev/null 2>&1; then
    ready=true
    break
  fi
  sleep 1
done
if [ "$ready" != "true" ]; then
  echo "ntfy did not become ready for device enrollment" >&2
  exit 1
fi

# The user's ACL on the orders topic is the grant; issuing a token never
# widens it. Re-asserting is idempotent and keeps a redeploy honest.
compose exec -T ntfy ntfy access "$NTFY_USER" "$NTFY_TOPIC" read-write >/dev/null

if [ "$ROTATE" = "true" ]; then
  # Best effort: remove the previous token carrying this device's label.
  compose exec -T ntfy ntfy token remove "dalfk-$LABEL" >/dev/null 2>&1 || true
fi

raw_token="$(compose exec -T ntfy ntfy token add --label="dalfk-$LABEL" "$NTFY_USER")"
token="$(printf '%s\n' "$raw_token" | awk '/^token / {print $2; exit}')"
if [ -z "$token" ]; then
  echo "could not parse the ntfy token from: $raw_token" >&2
  exit 1
fi

umask 077
printf '%s\n' "$token" > "$TOKEN_FILE"
chmod 600 "$TOKEN_FILE"

echo "enrolled device '$LABEL'; token stored at $TOKEN_FILE"
echo "subscribe in the ntfy app: https://<domain>/ntfy/  topic: $NTFY_TOPIC"
echo "token (shown once): $token"
