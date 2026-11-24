#!/usr/bin/env bash
# Provision the ntfy auth database and the orders-topic ACL (Story 4.1).
#
# ntfy ships deny-all by default. This script creates the per-device `orders`
# user, opens ONLY the orders topic as read-write for it, and issues one
# device token. The token is written to a 0600 file and printed once to the
# owner; the password comes from the droplet's generated secrets.
#
# The auth database is /var/lib/ntfy/user.db (NTFY_AUTH_FILE in compose.yaml),
# on the ntfy-data volume, so every step below is idempotent across redeploys.

set -euo pipefail

COMPOSE_FILE="${COMPOSE_FILE:-/srv/dalfk/compose.yaml}"
NTFY_USER="${NTFY_ORDERS_USER:-orders}"
NTFY_TOPIC="${NTFY_ORDERS_TOPIC:-orders}"
NTFY_PASSWORD="${NTFY_ORDERS_PASSWORD:?NTFY_ORDERS_PASSWORD is required}"
TOKEN_FILE="${NTFY_ORDERS_TOKEN_FILE:-/etc/dalfk/ntfy-orders-token}"

compose() {
  docker compose -f "$COMPOSE_FILE" "$@"
}

install -d -m 0750 "$(dirname "$TOKEN_FILE")"

# The server may still be initialising its auth DB right after `up -d`; wait
# for the CLI to answer before provisioning (bounded, never a hang).
ready=false
for _ in $(seq 1 30); do
  if compose exec -T ntfy ntfy user list >/dev/null 2>&1; then
    ready=true
    break
  fi
  sleep 1
done
if [ "$ready" != "true" ]; then
  echo "ntfy did not become ready for provisioning" >&2
  exit 1
fi

if ! compose exec -T ntfy ntfy user list 2>/dev/null \
  | grep -qE "(^|[[:space:]])${NTFY_USER}([[:space:]]|$)"; then
  # ntfy's documented script path: NTFY_PASSWORD avoids the interactive prompt.
  compose exec -T -e NTFY_PASSWORD="$NTFY_PASSWORD" \
    ntfy ntfy user add --role=user --ignore-exists "$NTFY_USER"
  echo "created ntfy user $NTFY_USER"
else
  echo "ntfy user $NTFY_USER already present"
fi

# The only open topic. Everything else stays at deny-all.
compose exec -T ntfy ntfy access "$NTFY_USER" "$NTFY_TOPIC" read-write
echo "ntfy ACL: $NTFY_USER -> $NTFY_TOPIC read-write"

# The service token below is for the app/shop surface (the Story-5.3 parrot
# publishes with the app's own credentials). Staff devices enroll with
# `ntfy-enroll-device.sh <label>` so each phone carries its own revocable
# token instead of sharing this one.

# Story 4.4 — the external uptime prober posts a plain webhook URL (free plans
# do not offer custom headers), so this one topic is write-only for everyone.
# It carries infrastructure alerts only: service name + up/down, never customer
# data (DR-3). Reading it still requires the device token below.
NTFY_ALERT_TOPIC="${NTFY_UPTIME_TOPIC:-uptime}"
compose exec -T ntfy ntfy access everyone "$NTFY_ALERT_TOPIC" write-only
compose exec -T ntfy ntfy access "$NTFY_USER" "$NTFY_ALERT_TOPIC" read-only
echo "ntfy ACL: everyone -> $NTFY_ALERT_TOPIC write-only; $NTFY_USER read-only"

if [ ! -s "$TOKEN_FILE" ]; then
  umask 077
  raw_token="$(compose exec -T ntfy ntfy token add --label=dalfk-orders "$NTFY_USER")"
  token="$(printf '%s\n' "$raw_token" | awk '/^token / {print $2; exit}')"
  if [ -z "$token" ]; then
    echo "could not parse the ntfy token from: $raw_token" >&2
    exit 1
  fi
  printf '%s\n' "$token" > "$TOKEN_FILE"
  chmod 600 "$TOKEN_FILE"
  echo "issued a device token; stored at $TOKEN_FILE (one-time display)"
else
  echo "device token already issued at $TOKEN_FILE"
fi
