import { afterEach, describe, expect, it, vi } from "vitest";

import { loginAction } from "./login";
import { recoverLoader } from "./recover";

afterEach(() => {
  vi.unstubAllGlobals();
});

function failure(
  data: Awaited<ReturnType<typeof recoverLoader>>,
): { ok: boolean; error: string } {
  if (data instanceof Response) throw new Error("unexpected redirect");
  return data;
}

function loaderArgs(url: string) {
  return { request: new Request(url) } as Parameters<typeof recoverLoader>[0];
}

function formRequest(fields: Record<string, string>): Request {
  const body = new FormData();
  for (const [key, value] of Object.entries(fields)) body.set(key, value);
  return new Request("https://admin.test/admin/login", {
    method: "POST",
    body,
  });
}

describe("magic-link landing", () => {
  it("refuses a link with no token in Arabic", async () => {
    const data = failure(
      await recoverLoader(loaderArgs("https://admin.test/admin/recover")),
    );
    expect(data.ok).toBe(false);
    expect(data.error).toContain("غير مكتمل");
  });

  it("posts the token once and forwards to the catalog", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(JSON.stringify({ account: { account_name: "owner" } }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      ),
    );

    const result = await recoverLoader(
      loaderArgs("https://admin.test/admin/recover?token=abc123def456"),
    );
    expect(result).toBeInstanceOf(Response);
    const location = (result as Response).headers.get("Location") ?? "";
    expect(location.endsWith("/books")).toBe(true);
  });

  it("renders the server's Arabic refusal for an expired link", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(
          JSON.stringify({
            detail: "انتهت صلاحية رابط الاستعادة. اطلب رابطًا جديدًا من شاشة الدخول.",
            code: "recovery_expired",
          }),
          { status: 400, headers: { "Content-Type": "application/json" } },
        ),
      ),
    );

    const data = failure(
      await recoverLoader(
        loaderArgs("https://admin.test/admin/recover?token=expired12345"),
      ),
    );
    expect(data.ok).toBe(false);
    expect(data.error).toContain("انتهت صلاحية");
  });
});

describe("owner recovery request", () => {
  it("returns the generic sent confirmation without revealing the account", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(
          JSON.stringify({
            detail: "إذا كان الحساب مالكًا وبريده مسجّلًا، فسيصل رابط استعادة.",
          }),
          { status: 202, headers: { "Content-Type": "application/json" } },
        ),
      ),
    );

    const result = await loginAction({
      request: formRequest({ intent: "recovery", account_name: "owner" }),
    } as Parameters<typeof loginAction>[0]);
    expect(result).toMatchObject({
      recoverySent: true,
      recoveryMessage:
        "إذا كان الحساب مالكًا وبريده مسجّلًا، فسيصل رابط استعادة.",
    });
  });

  it("asks for the owner account name before calling the API", async () => {
    const result = await loginAction({
      request: formRequest({ intent: "recovery", account_name: "  " }),
    } as Parameters<typeof loginAction>[0]);
    expect(result).toMatchObject({ recoverySent: false });
    expect(result && "error" in result ? result.error : "").toContain(
      "اسم حساب المالك",
    );
  });
});
