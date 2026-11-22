import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

const theme = readFileSync(
  fileURLToPath(new URL("./theme.css", import.meta.url)),
  "utf8",
);

describe("theme tokens", () => {
  it("declares the full sampled brand scale, 50 through 900", () => {
    for (const step of [50, 100, 200, 300, 400, 500, 600, 700, 800, 900]) {
      expect(theme).toContain(`--color-brand-${step}:`);
    }
    expect(theme).toContain("--color-brand-500: #be1348");
  });

  it("declares the ink and paper neutrals and documents frame as decorative", () => {
    expect(theme).toContain("--color-ink:");
    expect(theme).toContain("--color-ink-muted:");
    expect(theme).toContain("--color-ink-faint:");
    expect(theme).toContain("--color-paper:");
    expect(theme).toContain("--color-paper-tint:");
    expect(theme).toContain("--color-frame:");
    expect(theme).toContain("decorative only");
  });

  it("declares stock semantics for all three honest states", () => {
    expect(theme).toContain("--color-stock-available:");
    expect(theme).toContain("--color-stock-on-order:");
    expect(theme).toContain("--color-stock-out:");
  });

  it("declares success, warning, danger and the focus ring tokens", () => {
    expect(theme).toContain("--color-success:");
    expect(theme).toContain("--color-warning:");
    expect(theme).toContain("--color-danger:");
    expect(theme).toContain("--color-focus: #1a1a1a");
  });

  it("declares the display-to-micro type scale with line heights", () => {
    for (const step of [
      "display",
      "h1",
      "h2",
      "h3",
      "body",
      "body-lg",
      "meta",
      "label",
      "micro",
    ]) {
      expect(theme).toContain(`--text-${step}:`);
      expect(theme).toContain(`--text-${step}--line-height:`);
    }
  });

  it("declares the 4px spacing base and the self-hosted type families", () => {
    expect(theme).toContain("--spacing: 0.25rem");
    expect(theme).toContain('"Noto Naskh Arabic"');
    expect(theme).toContain('"Noto Sans Arabic"');
  });
});
