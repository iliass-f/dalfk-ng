/**
 * The decided above-fold font preload set (Story 1.4).
 *
 * Naskh 700 carries the book title (the `display` size); Sans 600 carries the
 * CTA and labels. Naskh 400 / Sans 400 arrive through `font-display: swap`.
 *
 * Measured compressed payload: 26,704 B (26.1 KB) — 45 KB budget, enforced by
 * `scripts/check-font-budget.mjs` and `tests/font-budget.test.ts`.
 */
export interface FontPreload {
  rel: "preload";
  href: string;
  as: "font";
  type: string;
  crossOrigin: "anonymous";
}

export const ABOVE_FOLD_FONT_BUDGET_BYTES = 45 * 1024;

export const FONT_PRELOADS: FontPreload[] = [
  {
    rel: "preload",
    href: "/fonts/noto-naskh-arabic-700.woff2",
    as: "font",
    type: "font/woff2",
    crossOrigin: "anonymous",
  },
  {
    rel: "preload",
    href: "/fonts/noto-sans-arabic-600.woff2",
    as: "font",
    type: "font/woff2",
    crossOrigin: "anonymous",
  },
];
