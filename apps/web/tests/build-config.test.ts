import { describe, expect, it } from "vitest";

import config from "../react-router.config";
import viteConfig from "../vite.config";

describe("public site build configuration", () => {
  it("prerenders every route with no request-time server", () => {
    expect(config.ssr).toBe(false);
    expect(config.prerender).toBe(true);
  });

  it("overrides Vite's default target with the RRv7 floor", () => {
    expect(viteConfig.build?.target).toEqual([
      "chrome71",
      "edge79",
      "firefox65",
      "safari12.1",
      "ios12.2",
    ]);
  });
});
