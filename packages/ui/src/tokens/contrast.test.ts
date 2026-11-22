import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

/**
 * The palette's honesty claim, re-measured rather than trusted. Values must
 * match the UX specification (step 9, "Contrast, verified"); these are the
 * ratios the acceptance criteria name.
 */
const theme = readFileSync(
  fileURLToPath(new URL("./theme.css", import.meta.url)),
  "utf8",
);

const hexes = new Map<string, string>();
for (const match of theme.matchAll(/--color-([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})/g)) {
  hexes.set(match[1], match[2]);
}

function luminance(hex: string): number {
  const channels = [1, 3, 5].map((offset) => {
    const value = Number.parseInt(hex.slice(offset, offset + 2), 16) / 255;
    return value <= 0.03928
      ? value / 12.92
      : Math.pow((value + 0.055) / 1.055, 2.4);
  });
  const [r, g, b] = channels;
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(foreground: string, background: string): number {
  const a = luminance(foreground);
  const b = luminance(background);
  const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  return Math.round(ratio * 100) / 100;
}

function token(name: string): string {
  const value = hexes.get(name);
  if (!value) throw new Error(`Missing token --color-${name}`);
  return value;
}

const paper = token("paper");

describe("token contrast (UX spec, measured)", () => {
  it("brand-500 on paper is 6.22:1", () => {
    expect(contrast(token("brand-500"), paper)).toBe(6.22);
  });

  it("ink on paper is 17.40:1 (AAA)", () => {
    expect(contrast(token("ink"), paper)).toBe(17.4);
  });

  it("secondary and tertiary inks hold their documented ratios", () => {
    expect(contrast(token("ink-muted"), paper)).toBe(8.86);
    expect(contrast(token("ink-faint"), paper)).toBe(5.33);
  });

  it("every stock token is at least 5.02:1", () => {
    for (const state of ["stock-available", "stock-on-order", "stock-out"]) {
      expect(contrast(token(state), paper)).toBeGreaterThanOrEqual(5.02);
    }
  });

  it("brand-700 and brand-900 hold their AAA ratios", () => {
    expect(contrast(token("brand-700"), paper)).toBe(8.09);
    expect(contrast(token("brand-900"), paper)).toBe(10.85);
  });

  it("the focus ring is ink, not the brand colour", () => {
    expect(token("focus")).toBe(token("ink"));
  });

  it("frame is documented decorative-only (1.21:1 — fails meaning-bearing use)", () => {
    expect(contrast(token("frame"), paper)).toBe(1.21);
  });
});
