import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

const theme = readFileSync(
  fileURLToPath(new URL("./theme.css", import.meta.url)),
  "utf8",
);

describe("theme tokens", () => {
  it("declares the sampled brand scale", () => {
    expect(theme).toContain("--color-brand-500: #be1348");
    expect(theme).toContain("--color-brand-700");
    expect(theme).toContain("--color-brand-900");
  });

  it("declares stock semantics for all three honest states", () => {
    expect(theme).toContain("--color-stock-available");
    expect(theme).toContain("--color-stock-on-order");
    expect(theme).toContain("--color-stock-out");
  });
});
