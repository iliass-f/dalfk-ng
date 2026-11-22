import { describe, expect, it } from "vitest";

import config from "../react-router.config";
import viteConfig from "../vite.config";

describe("public site build configuration", () => {
  it("prerenders every canonical path with no request-time server", () => {
    expect(config.ssr).toBe(false);
    expect(typeof config.prerender).toBe("object");
    if (typeof config.prerender !== "object" || config.prerender === null) {
      throw new Error("prerender must be a paths object");
    }
    expect(typeof config.prerender.paths).toBe("function");
    expect(config.prerender.concurrency).toBe(4);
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
