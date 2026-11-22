import { describe, expect, it } from "vitest";

import viteConfig from "../vite.config";

describe("admin build configuration", () => {
  it("is mounted under /admin/", () => {
    expect(viteConfig.base).toBe("/admin/");
  });

  it("inherits the public site's browser floor", () => {
    expect(viteConfig.build?.target).toEqual([
      "chrome71",
      "edge79",
      "firefox65",
      "safari12.1",
      "ios12.2",
    ]);
  });
});
