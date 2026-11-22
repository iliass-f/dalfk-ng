import { readFileSync, statSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import { ABOVE_FOLD_FONT_BUDGET_BYTES } from "../app/fonts";

const fontPath = (name: string) =>
  fileURLToPath(new URL(`../public/fonts/${name}`, import.meta.url));

const PRELOAD = [
  "noto-naskh-arabic-700.woff2",
  "noto-sans-arabic-600.woff2",
];
const SWAP = ["noto-naskh-arabic-400.woff2", "noto-sans-arabic-400.woff2"];

describe("above-fold font payload", () => {
  it("keeps the preload set within the 45 KB sub-budget", () => {
    const bytes = PRELOAD.reduce((total, name) => total + statSync(fontPath(name)).size, 0);
    expect(bytes).toBeLessThanOrEqual(ABOVE_FOLD_FONT_BUDGET_BYTES);
  });

  it("ships all four faces as WOFF2 subsets", () => {
    for (const name of [...PRELOAD, ...SWAP]) {
      const buffer = readFileSync(fontPath(name));
      expect(buffer.subarray(0, 4).toString("latin1")).toBe("wOF2");
      // A subset, not the full variable font (those are ~94–166 KB).
      expect(buffer.byteLength).toBeLessThan(32 * 1024);
    }
  });
});
