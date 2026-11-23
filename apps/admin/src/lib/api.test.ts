import { afterEach, describe, expect, it, vi } from "vitest";

import {
  ApiError,
  apiFetch,
  errorMessageFromPayload,
  fetchSession,
} from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("error message normalization", () => {
  it("reads the auth/validation envelope", () => {
    expect(
      errorMessageFromPayload({
        detail: "يجب تسجيل الدخول أولًا.",
        code: "not_authenticated",
      }),
    ).toEqual({
      messageAr: "يجب تسجيل الدخول أولًا.",
      code: "not_authenticated",
    });
  });

  it("reads the media pipeline envelope", () => {
    expect(
      errorMessageFromPayload({
        error: {
          code: "image_too_large",
          message_ar: "الملف أكبر من 15 ميغابايت. صوّره من جديد.",
        },
      }),
    ).toEqual({
      messageAr: "الملف أكبر من 15 ميغابايت. صوّره من جديد.",
      code: "image_too_large",
    });
  });

  it("never surfaces an unknown shape — it answers in Arabic", () => {
    const result = errorMessageFromPayload(["validation", "detail"]);
    expect(result.code).toBe("api_error");
    expect(result.messageAr).toContain("تعذّر");
  });
});

describe("apiFetch", () => {
  it("throws ApiError carrying the Arabic sentence and machine code", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(
          JSON.stringify({
            detail: "انتهت الجلسة. سجّل الدخول من جديد.",
            code: "session_expired",
          }),
          { status: 401, headers: { "Content-Type": "application/json" } },
        ),
      ),
    );

    await expect(apiFetch("/api/admin/books")).rejects.toMatchObject({
      name: "ApiError",
      message: "انتهت الجلسة. سجّل الدخول من جديد.",
      code: "session_expired",
      status: 401,
    });
  });

  it("answers a network failure in Arabic, not a browser exception", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new TypeError("Failed to fetch");
      }),
    );

    await expect(apiFetch("/api/admin/books")).rejects.toBeInstanceOf(ApiError);
    await expect(apiFetch("/api/admin/books")).rejects.toMatchObject({
      status: 0,
      code: "network_error",
    });
  });

  it("returns the parsed body on success", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(JSON.stringify({ account: { account_name: "chafika" } }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );
    await expect(fetchSession()).resolves.toEqual({
      account_name: "chafika",
    });
  });
});
