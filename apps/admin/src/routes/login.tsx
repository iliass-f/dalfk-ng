import { useState } from "react";
import { Form, redirect, useActionData, useNavigation } from "react-router";

import { Seal } from "@dalfk/ui";

import { ApiError, fetchSession, loginAccount } from "../lib/api";
import { RouteErrorBoundary } from "./root";
import { adminStrings } from "../strings";

export const loginStrings = {
  accountRequired: "أدخل اسم الحساب أولًا.",
} as const;

interface LoginActionData {
  error: string;
  accountName: string;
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
  const accountName = String(form.get("account_name") ?? "").trim();
  const code = String(form.get("code") ?? "").trim();
  const password = String(form.get("password") ?? "");
  const mode = String(form.get("mode") ?? "staff");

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

export default function LoginRoute() {
  const actionData = useActionData<typeof loginAction>();
  const navigation = useNavigation();
  const [mode, setMode] = useState<"staff" | "owner">("staff");
  const busy = navigation.state === "submitting";

  return (
    <main className="mx-auto w-full max-w-md px-4 py-16">
      <div className="flex items-center gap-2 text-brand-900">
        <Seal size={32} />
        <span className="font-naskh text-h3 font-bold">{adminStrings.brand}</span>
      </div>

      <h1 className="mt-6 font-naskh text-h1 font-bold text-brand-900">
        {adminStrings.loginTitle}
      </h1>
      <p className="mt-2 font-sans-ar text-body text-ink-muted">
        {adminStrings.loginIntro}
      </p>

      <Form method="post" className="mt-6 flex flex-col gap-4">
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

      <button
        type="button"
        onClick={() => setMode(mode === "staff" ? "owner" : "staff")}
        className="mt-4 inline-flex min-h-14 items-center font-sans-ar text-label text-brand-700 underline underline-offset-2"
      >
        {mode === "owner" ? adminStrings.staffMode : adminStrings.ownerMode}
      </button>
    </main>
  );
}
