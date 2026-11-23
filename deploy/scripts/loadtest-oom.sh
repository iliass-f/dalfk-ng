#!/usr/bin/env bash
# Story 4.5 — count OOM-killed services after the coincidence load test.
#
# Prints one integer (the number of OOM-killed `app`/`builder` containers).
# The load runner parses this as a pass/fail gate: any non-zero value means the
# 1 GB envelope did not hold and the pre-authorized 2 GB bump fires.

set -uo pipefail

COMPOSE_FILE="${COMPOSE_FILE:-/srv/dalfk/compose.yaml}"
count=0

for service in app builder; do
  # `-a` keeps the container that was OOM-killed even after a restart; the
  # restarted replacement would otherwise hide the failure.
  containers="$(docker compose -f "$COMPOSE_FILE" ps -a -q "$service" 2>/dev/null)"
  for container in $containers; do
    [ -z "$container" ] && continue
    killed="$(docker inspect --format '{{.State.OOMKilled}}' "$container" 2>/dev/null)"
    if [ "$killed" = "true" ]; then
      count=$((count + 1))
    fi
  done
done

printf '%s\n' "$count"
