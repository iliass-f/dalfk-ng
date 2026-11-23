import { useState } from "react";
import { Form, redirect, useActionData, useNavigation } from "react-router";

import { Seal, SealDefs } from "@dalfk/ui";

import { ApiError, apiFetch, fetchSession, loginAccount } from "../lib/api";
import { RouteErrorBoundary } from "./root";
import { adminStrings, recoveryStrings } from "../strings";

export const loginStrings = {
  accountRequired: "أدخل اسم الحساب أولًا.",
} as const;

export interface LoginActionData {
  error?: string;
  accountName?: string;
  recoverySent?: boolean;
  recoveryMessage?: string;
}

/** Already signed in? The login route has nothing to offer. */
export async function loginLoader() {
  try {
    await fetchSession();
    return redirect("/books");
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      return null;
    }
    throw error;
  }
}

export async function loginAction({ request }: { request: Request }) {
  const form = await request.formData();
  const intent = String(form.get("intent") ?? "login");
  const accountName = String(form.get("account_name") ?? "").trim();
  const code = String(form.get("code") ?? "").trim();
  const password = String(form.get("password") ?? "");
  const mode = String(form.get("mode") ?? "staff");

  if (intent === "recovery") {
    if (!accountName) {
      return {
        error: recoveryStrings.accountRequired,
        accountName,
        recoverySent: false,
      } satisfies LoginActionData;
    }
    try {
      const body = await apiFetch<{ detail: string }>(
        "/api/auth/recovery/request",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ account_name: accountName }),
        },
      );
      return {
        recoverySent: true,
        recoveryMessage: body.detail,
        accountName,
      } satisfies LoginActionData;
    } catch (error) {
      if (error instanceof ApiError) {
        return {
          error: error.message,
          accountName,
          recoverySent: false,
        } satisfies LoginActionData;
      }
      throw error;
    }
  }

  if (!accountName) {
    return {
      error: loginStrings.accountRequired,
      accountName,
    } satisfies LoginActionData;
  }

  try {
    await loginAccount({
      accountName,
      code,
      password: mode === "owner" ? password : undefined,
    });
    return redirect("/books");
  } catch (error) {
    if (error instanceof ApiError) {
      return {
        error: error.message,
        accountName,
      } satisfies LoginActionData;
    }
    throw error;
  }
}

export function LoginRouteBoundary() {
  return <RouteErrorBoundary />;
}

type Mode = "staff" | "owner" | "recovery";

export default function LoginRoute() {
  const actionData = useActionData<typeof loginAction>();
  const navigation = useNavigation();
  const [mode, setMode] = useState<Mode>("staff");
  const busy = navigation.state === "submitting";
  const recoveryMode = mode === "recovery";

  return (
    <main className="mx-auto w-full max-w-md px-4 py-16">
      <SealDefs />
      <div className="flex items-center gap-2 text-brand-900">
        <Seal size={32} />
        <span className="font-naskh text-h3 font-bold">{adminStrings.brand}</span>
      </div>

      <h1 className="mt-6 font-naskh text-h1 font-bold text-brand-900">
        {recoveryMode ? recoveryStrings.title : adminStrings.loginTitle}
      </h1>
      <p className="mt-2 font-sans-ar text-body text-ink-muted">
        {recoveryMode ? recoveryStrings.intro : adminStrings.loginIntro}
      </p>

      {recoveryMode && actionData?.recoverySent ? (
        <section
          aria-live="polite"
          className="mt-6 border border-brand-700 bg-paper p-4"
        >
          <h2 className="font-naskh text-h3 font-bold text-brand-900">
            {recoveryStrings.sentTitle}
          </h2>
          <p className="mt-2 font-sans-ar text-body text-ink">
            {actionData.recoveryMessage ?? recoveryStrings.sent}
          </p>
          <button
            type="button"
            onClick={() => setMode("staff")}
            className="mt-4 inline-flex min-h-14 items-center border border-frame px-4 font-sans-ar text-label font-semibold text-brand-700 hover:border-brand-500"
          >
            {recoveryStrings.backToLogin}
          </button>
        </section>
      ) : recoveryMode ? (
        <Form method="post" className="mt-6 flex flex-col gap-4">
          <input type="hidden" name="intent" value="recovery" />
          <label className="flex flex-col gap-1 font-sans-ar text-label text-ink">
            {recoveryStrings.accountName}
            <input
              name="account_name"
              autoComplete="username"
              required
              defaultValue={actionData?.accountName ?? ""}
              className="min-h-14 w-full border border-frame bg-paper px-3 text-body text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
            />
          </label>

          {actionData?.error && (
            <p
              role="alert"
              className="border border-stock-out p-3 font-sans-ar text-meta text-stock-out"
            >
              {actionData.error}
            </p>
          )}

          <button
            type="submit"
            aria-busy={busy}
            className="inline-flex min-h-14 items-center justify-center border border-brand-700 bg-brand-700 px-5 font-sans-ar text-body font-semibold text-paper hover:bg-brand-900 disabled:opacity-60"
          >
            {busy ? recoveryStrings.sending : recoveryStrings.send}
          </button>

          <button
            type="button"
            onClick={() => setMode("staff")}
            className="inline-flex min-h-14 items-center self-start font-sans-ar text-label text-brand-700 underline underline-offset-2"
          >
            {recoveryStrings.backToLogin}
          </button>
        </Form>
      ) : (
        <>
          <Form method="post" className="mt-6 flex flex-col gap-4">
            <input type="hidden" name="intent" value="login" />
            <input type="hidden" name="mode" value={mode} />

            <label className="flex flex-col gap-1 font-sans-ar text-label text-ink">
              {adminStrings.accountName}
              <input
                name="account_name"
                autoComplete="username"
                required
                defaultValue={actionData?.accountName ?? ""}
                className="min-h-14 w-full border border-frame bg-paper px-3 text-body text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
              />
            </label>

            <label className="flex flex-col gap-1 font-sans-ar text-label text-ink">
              {adminStrings.code}
              <input
                name="code"
                inputMode="numeric"
                pattern="[0-9 ]*"
                autoComplete="one-time-code"
                maxLength={7}
                className="min-h-14 w-full border border-frame bg-paper px-3 font-sans-latin text-body text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
              />
            </label>

            {mode === "owner" && (
              <label className="flex flex-col gap-1 font-sans-ar text-label text-ink">
                {adminStrings.ownerPassword}
                <input
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  maxLength={200}
                  className="min-h-14 w-full border border-frame bg-paper px-3 text-body text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
                />
              </label>
            )}

            {actionData?.error && (
              <p
                role="alert"
                className="border border-stock-out p-3 font-sans-ar text-meta text-stock-out"
              >
                {actionData.error}
              </p>
            )}

            <button
              type="submit"
              aria-busy={busy}
              className="inline-flex min-h-14 items-center justify-center border border-brand-700 bg-brand-700 px-5 font-sans-ar text-body font-semibold text-paper hover:bg-brand-900 disabled:opacity-60"
            >
              {busy ? adminStrings.signingIn : adminStrings.signIn}
            </button>
          </Form>

          <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2">
            <button
              type="button"
              onClick={() => setMode(mode === "staff" ? "owner" : "staff")}
              className="inline-flex min-h-14 items-center font-sans-ar text-label text-brand-700 underline underline-offset-2"
            >
              {mode === "owner" ? adminStrings.staffMode : adminStrings.ownerMode}
            </button>
            <button
              type="button"
              onClick={() => setMode("recovery")}
              className="inline-flex min-h-14 items-center font-sans-ar text-label text-brand-700 underline underline-offset-2"
            >
              {recoveryStrings.forgot}
            </button>
          </div>
        </>
      )}
    </main>
  );
}
