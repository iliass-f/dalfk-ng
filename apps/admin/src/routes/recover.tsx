import type { LoaderFunctionArgs } from "react-router";
import { Link, redirect, useLoaderData } from "react-router";

import { Seal, SealDefs } from "@dalfk/ui";

import { ApiError, apiFetch } from "../lib/api";
import { adminStrings, recoveryStrings } from "../strings";
import { RouteErrorBoundary } from "./root";

/**
 * The admin's magic-link landing page (Story 2.7). The token is posted to the
 * API so it never appears in a second URL/log line; a successful exchange sets
 * the normal signed session cookie and forwards to the catalog.
 */
export async function recoverLoader({ request }: LoaderFunctionArgs) {
  const token = new URL(request.url).searchParams.get("token") ?? "";
  if (!token) {
    return { ok: false, error: recoveryStrings.missingToken };
  }

  try {
    await apiFetch<{ account: { account_name: string } }>(
      "/api/auth/recovery/consume",
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token }),
      },
    );
    return redirect("/books");
  } catch (error) {
    if (error instanceof ApiError) {
      return { ok: false, error: error.message };
    }
    return { ok: false, error: recoveryStrings.generic };
  }
}

export function RecoverRouteBoundary() {
  return <RouteErrorBoundary />;
}

export default function RecoverRoute() {
  const data = useLoaderData<typeof recoverLoader>();

  return (
    <main className="mx-auto w-full max-w-md px-4 py-16">
      <SealDefs />
      <div className="flex items-center gap-2 text-brand-900">
        <Seal size={32} />
        <span className="font-naskh text-h3 font-bold">{adminStrings.brand}</span>
      </div>

      <h1 className="mt-6 font-naskh text-h1 font-bold text-brand-900">
        {recoveryStrings.consumeTitle}
      </h1>

      {data.ok ? (
        <p role="status" className="mt-3 font-sans-ar text-body text-ink-muted">
          {recoveryStrings.sent}
        </p>
      ) : (
        <p
          role="alert"
          className="mt-3 border border-stock-out p-4 font-sans-ar text-body text-stock-out"
        >
          {data.error ?? recoveryStrings.consumeFailed}
        </p>
      )}

      <Link
        to="/login"
        className="mt-6 inline-flex min-h-14 items-center border border-brand-700 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50"
      >
        {recoveryStrings.goToLogin}
      </Link>
    </main>
  );
}
