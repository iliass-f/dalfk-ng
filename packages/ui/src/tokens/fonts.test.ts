import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

const css = readFileSync(
  fileURLToPath(new URL("./fonts.css", import.meta.url)),
  "utf8",
);

const faces = [...css.matchAll(/@font-face\s*\{([\s\S]*?)\}/g)].map(
  (match) => match[1],
);

describe("self-hosted font faces", () => {
  it("declares Naskh 400/700 and Sans 400/600", () => {
    expect(faces).toHaveLength(4);
    for (const family of ["Noto Naskh Arabic", "Noto Sans Arabic"]) {
      expect(css).toContain(`font-family: "${family}"`);
    }
    for (const weight of [400, 600, 700]) {
      expect(css).toContain(`font-weight: ${weight};`);
    }
  });

  it("swaps rather than blocking first paint on every face", () => {
    expect(faces).toHaveLength(4);
    for (const face of faces) {
      expect(face).toContain("font-display: swap");
    }
  });

  it("serves only same-origin subsets with a scoped unicode-range", () => {
    expect(css).not.toContain("fonts.gstatic.com");
    for (const face of faces) {
      expect(face).toContain('src: url("/fonts/');
      expect(face).toContain("unicode-range:");
    }
  });
});
