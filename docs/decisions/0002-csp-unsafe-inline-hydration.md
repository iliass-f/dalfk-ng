# 0002 — `script-src 'unsafe-inline'` for React Router hydration

- **Status:** accepted (Story 1.12, 2026-11-23)
- **Context:** React Router 7's prerender writes per-page hydration data into
  inline `<script>` elements (`window.__reactRouterContext`, the stream
  controller, `$RC`, `$RB`). The Story-1.1 policy — `script-src 'self'` — blocked
  every one of them, so React never hydrated on any public page: search stayed
  empty, the header search disclosure could not open under script control, and
  the jacket overlay never mounted. CI stayed green because the Playwright
  gates served the static volume directly (no Caddy header), and the no-JS gate
  intentionally proves HTML-only content.
- **Decision:** the Caddy policy keeps every directive strict but sets
  `script-src 'self' 'unsafe-inline'`:
  `default-src 'self'; base-uri 'self'; form-action 'self'; object-src 'none';
  frame-ancestors 'self'; frame-src 'self'; img-src 'self' data: blob:;
  font-src 'self'; style-src 'self' 'unsafe-inline';
  script-src 'self' 'unsafe-inline'; worker-src 'self' blob:; connect-src 'self'`.
- **Why not hashes or nonces:** hydration data differs per page, so a single
  global hash list cannot cover it. A per-page `<meta>` CSP collides with the
  browser's header + meta intersection rule — the header would still block the
  inline scripts unless HTML responses dropped the header and re-asserted it
  per matcher for `/api`/`/admin`. Nonce support in RR7 remains unclear.
- **Compensating controls:** the nh3 allow-list sanitizer is the only path for
  user-supplied description markup (`test_description_sanitizer_xss_fixtures`);
  no third-party JavaScript exists anywhere (DR-3); every other CSP directive
  stays unchanged and strict; and the real-stack hydration probe (Story 1.12) /
  compose-smoke gate (Story 1.13) makes any future header regression visible.
- **Consequences:** the checked-in policy is asserted by
  `server/tests/test_deploy_contract.py`, including a scan of the `deploy/`
  tree so future staging/production templates cannot quietly reintroduce the
  blocking policy. A stricter script CSP may be revisited post-cutover as an
  optional hardening item, but it is not sequenced for launch.
- **Provenance:** architecture "Transport & security headers"
  (2026-11-23 amendment), sprint-change-proposal-2026-11-23.md §A, Story 1.12.
