#!/usr/bin/env bash
# Standing production checks (Story 4.4) — one host entry point beside the
# backup scripts. The three NFR cadences are not one-time launch checks:
#
#   lighthouse  Monday 04:00  mobile Lighthouse on home, catalog and the first
#                              published book pages; performance >= 90, LCP
#                              <= 2.5 s, <= 1 MB (NFR-1/2/3)
#   tls         daily 04:30   external TLS grade after Caddy renews its
#                              certificate; the scan fires on the renewal log
#                              event, never blindly (NFR-9)
#   pin-review  1st 05:00     re-evaluate the pdf.js 2.16.x legacy pin against
#                              the NFR-15 device floor (advisory tickler)
#
# Each command runs inside the app container (the same image the site serves
# from), prints one JSON report, and appends it under
# /var/lib/dalfk/reports. A failed check exits non-zero so cron mail notices.
#
#   ./checks.sh lighthouse
#   DALFK_TLS_FORCE=1 ./checks.sh tls     # scan even without a fresh renewal
#   ./checks.sh pin-review
#   ./checks.sh all
#
# Environment (see /etc/dalfk/checks.env, written by Ansible):
#   COMPOSE_FILE                    default /srv/dalfk/compose.yaml
#   DALFK_CHECKS_ENV                default /etc/dalfk/checks.env
#   DALFK_CHECKS_REPORT_DIR         default /var/lib/dalfk/reports
#   DALFK_PUBLIC_ORIGIN             public site origin
#   DALFK_PDFJS_PIN                 pin read from apps/web/package.json
#   DALFK_PSI_API_KEY               optional PageSpeed Insights key
#   DALFK_UPTIME_STATUS_URL         external prober's public status page
#   DALFK_TLS_FORCE                 1 = scan without a renewal event

set -uo pipefail
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

COMPOSE_FILE="${COMPOSE_FILE:-/srv/dalfk/compose.yaml}"
CHECKS_ENV="${DALFK_CHECKS_ENV:-/etc/dalfk/checks.env}"
REPORT_DIR="${DALFK_CHECKS_REPORT_DIR:-/var/lib/dalfk/reports}"
TLS_STAMP_FILE="$REPORT_DIR/tls-last-scan"

if [ -f "$CHECKS_ENV" ]; then
  # shellcheck disable=SC1090
  . "$CHECKS_ENV"
fi

ORIGIN="${DALFK_PUBLIC_ORIGIN:-https://daralafak.com}"
PDFJS_PIN="${DALFK_PDFJS_PIN:-}"

log() { printf '[checks %s] %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$*"; }
compose() { docker compose -f "$COMPOSE_FILE" "$@"; }
in_app() { compose exec -T app uv run --no-sync python -m app.production_checks "$@"; }

run_report() {
  # $1 = report prefix; the rest is the production_checks argv.
  local name="$1"
  shift
  install -d -m 0755 "$REPORT_DIR"
  local report
  local status
  report="$(in_app "$@")"
  status=$?
  printf '%s\n' "$report" >"$REPORT_DIR/$name-$(date -u +%Y%m%dT%H%M%SZ).json"
  printf '%s\n' "$report"
  return "$status"
}

lighthouse() {
  log "weekly production Lighthouse (home, catalog, top book pages)"
  run_report lighthouse lighthouse --origin "$ORIGIN"
}

tls() {
  install -d -m 0755 "$REPORT_DIR"
  # First run after install = the launch baseline; afterwards only a renewal
  # (or an explicit force) triggers a fresh external grade.
  if [ "${DALFK_TLS_FORCE:-0}" != "1" ] && [ -s "$TLS_STAMP_FILE" ]; then
    # Caddy logs `certificate obtained` and `certificate renewed`; a scan only
    # matters after one of those. The stamp records the last scan start so a
    # redeploy that re-obtains the certificate triggers a fresh grade.
    local since
    since="$(cat "$TLS_STAMP_FILE")"
    local renewals
    renewals="$(compose logs --since "$since" caddy 2>/dev/null \
      | grep -ciE 'certificate (obtained|renewed)' || true)"
    if [ "${renewals:-0}" -eq 0 ]; then
      log "no Caddy renewal since $since; TLS scan skipped (use DALFK_TLS_FORCE=1)"
      return 0
    fi
    log "Caddy renewal detected since $since; scanning the TLS grade"
  fi

  local status=0
  date -u +%Y-%m-%dT%H:%M:%SZ >"$TLS_STAMP_FILE"
  run_report tls tls || status=$?
  return "$status"
}

pin_review() {
  if [ -z "$PDFJS_PIN" ]; then
    log "DALFK_PDFJS_PIN is unset; cannot review the pin"
    return 1
  fi
  log "monthly pdf.js pin review ($PDFJS_PIN vs the NFR-15 device floor)"
  # Advisory: the reference-device pass is human; the tickler records it.
  run_report pin-review pin-review --pin "$PDFJS_PIN"
}

usage() {
  sed -n '2,34p' "$0" | sed 's/^# \{0,1\}//'
}

command="${1:-}"
case "$command" in
  lighthouse) lighthouse ;;
  tls) tls ;;
  pin-review) pin_review ;;
  all)
    status=0
    lighthouse || status=$?
    tls || status=$?
    pin_review || status=$?
    exit "$status"
    ;;
  *) usage; exit 2 ;;
esac
