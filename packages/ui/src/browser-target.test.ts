import { describe, expect, it } from "vitest";

import { BROWSER_FLOOR_LABEL, BROWSER_TARGET } from "./browser-target";

describe("browser floor", () => {
  it("pins the React Router v7 documented floor", () => {
    expect(BROWSER_TARGET).toEqual([
      "chrome71",
      "edge79",
      "firefox65",
      "safari12.1",
      "ios12.2",
    ]);
    expect(BROWSER_FLOOR_LABEL).toContain("Chrome 71");
    expect(BROWSER_FLOOR_LABEL).toContain("iOS Safari 12.2");
  });

  it("never falls back to Vite's baseline-widely-available default", () => {
    expect(BROWSER_TARGET.join(",")).not.toContain("chrome111");
    expect(BROWSER_TARGET.join(",")).not.toContain("safari16.4");
  });
});
