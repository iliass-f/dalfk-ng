# 0001 — Browser-floor runtime mechanism

- **Status:** accepted (Story 1.1), re-tested in Story 1.11
- **Context:** NFR-15 requires the public site to work on a 2016-era Android
  (Android 6+/Chrome, iOS 12+ Safari). React Router v7 documents an ES2018 +
  `globalThis` baseline: Chrome 71, Edge 79, Firefox 65, Safari 12.1 and iOS
  Safari 12.2. Vite 8's default target is `baseline-widely-available`
  (Chrome 111 / Safari 16.4), so both `apps/web` and `apps/admin` pin
  `build.target` to `BROWSER_TARGET` in `packages/ui/src/browser-target.ts`.
  esbuild's target only downlevels syntax; it adds no API polyfills.
- **Decision:** **prerender-first, interactivity enhanced.** The floor is held
  by shipping complete, readable, navigable HTML from the prerender and
  hydrating progressively. We do **not** add a `@vitejs/plugin-legacy`-class
  polyfill bundle at R1. React 19's runtime floor is verified against the
  reference devices in Story 1.11; only if hydration fails there do we add
  core-web polyfills for post-ES2018 APIs or fall back to React 18 (a
  configuration swap inside React Router, not an architectural change).
- **Consequences:** The no-JS gate (NFR-16) is the primary safety net and is
  tested from Story 1.5 onward. Story 1.11 owns the on-device hydration smoke
  check on iOS 12 and records the pass/fail evidence. If the check fails, the
  named fallback is the polyfill bundle (or React 18), applied to both apps so
  they keep one floor.
- **Provenance:** architecture §"Selected Starter", NFR-15, NFR-16; the
  pdf.js 2.16 legacy pin carries its own polyfills for the summary reader.
