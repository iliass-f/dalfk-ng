/**
 * The single source of truth for the browser floor.
 *
 * React Router v7 documents an ES2018 + `globalThis` baseline:
 * Chrome 71, Edge 79, Firefox 65, Safari 12.1 and iOS Safari 12.2.
 * Vite's default target (`baseline-widely-available`, Chrome 111 / Safari 16.4)
 * is far above that floor, so both frontends pin `build.target` to this list.
 *
 * esbuild downlevels *syntax* only; see
 * `docs/decisions/0001-browser-floor-mechanism.md` for the named runtime
 * mechanism that covers post-ES2018 APIs.
 */
export const BROWSER_TARGET = [
  "chrome71",
  "edge79",
  "firefox65",
  "safari12.1",
  "ios12.2",
] as const;

export const BROWSER_FLOOR_LABEL =
  "Chrome 71 / Edge 79 / Firefox 65 / Safari 12.1 / iOS Safari 12.2";
