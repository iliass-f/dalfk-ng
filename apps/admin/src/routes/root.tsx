import {
  isRouteErrorResponse,
  Link,
  Outlet,
  redirect,
  useLoaderData,
  useRouteError,
} from "react-router";

import { ApiError, fetchSession } from "../lib/api";
import { AdminShell } from "../shell";
import { adminStrings } from "../strings";

/**
 * The authenticated shell route.
 *
 * The loader is the auth gate: a missing/expired session redirects to the
 * login route before any admin markup renders. A network failure is surfaced
 * as the Arabic error boundary instead of a misleading "please sign in".
 */
export async function rootLoader() {
  try {
    return { account: await fetchSession() };
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      throw redirect("/login");
    }
    throw error;
  }
}

export default function RootRoute() {
  const { account } = useLoaderData<typeof rootLoader>();
  return (
    <AdminShell account={account}>
      <Outlet />
    </AdminShell>
  );
}

export function NotFoundRoute() {
  return (
    <section>
      <h1 className="font-naskh text-h1 font-bold text-brand-900">
        {adminStrings.notFound}
      </h1>
      <Link
        to="/books"
        className="mt-4 inline-flex min-h-14 items-center border border-brand-700 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50"
      >
        {adminStrings.backToBooks}
      </Link>
    </section>
  );
}

export function RootHydrateFallback() {
  return (
    <div className="min-h-screen bg-paper" aria-busy="true">
      <p role="status" className="sr-only">
        {adminStrings.loading}
      </p>
      <div className="mx-auto w-full max-w-6xl px-4 py-6">
        <div className="h-14 w-64 bg-paper-tint" />
      </div>
    </div>
  );
}

/** Arabic plain-language failures only — no raw code, no stack trace. */
export function ErrorPanel() {
  const error = useRouteError();

  let message: string = adminStrings.genericError;
  if (error instanceof ApiError) {
    message = error.message;
  } else if (isRouteErrorResponse(error)) {
    message = error.status === 404 ? adminStrings.notFound : adminStrings.genericError;
  }

  return (
    <div>
      <h1 className="font-naskh text-h1 font-bold text-brand-900">
        {adminStrings.errorTitle}
      </h1>
      <p
        role="alert"
        className="mt-3 border border-stock-out p-4 font-sans-ar text-body text-stock-out"
      >
        {message}
      </p>
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="inline-flex min-h-14 items-center border border-brand-700 bg-brand-700 px-5 font-sans-ar text-body font-semibold text-paper hover:bg-brand-900"
        >
          {adminStrings.retry}
        </button>
        <Link
          to="/books"
          className="inline-flex min-h-14 items-center border border-frame px-5 font-sans-ar text-body font-semibold text-brand-700 hover:border-brand-500"
        >
          {adminStrings.backToBooks}
        </Link>
      </div>
    </div>
  );
}

/** Top-level (no-shell) error boundary, e.g. the login route or the gate. */
export function RouteErrorBoundary() {
  return (
    <main className="mx-auto w-full max-w-2xl px-4 py-10">
      <ErrorPanel />
    </main>
  );
}
