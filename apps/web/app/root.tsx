import type { ReactNode } from "react";
import {
  isRouteErrorResponse,
  Links,
  Meta,
  Outlet,
  Scripts,
  ScrollRestoration,
} from "react-router";

import type { Route } from "./+types/root";
import "./app.css";
import { FONT_PRELOADS } from "./fonts";
import { DocumentShell } from "./shell";
import { SealDefs } from "@dalfk/ui";
import { rootStrings } from "./strings";

export const links: Route.LinksFunction = () => [
  ...FONT_PRELOADS,
  // The seal favicon, one inline SVG reused from the visual language.
  { rel: "icon", href: "/favicon.svg", type: "image/svg+xml" },
];

export function Layout({ children }: { children: ReactNode }) {
  return (
    <DocumentShell
      head={
        <>
          <Meta />
          <Links />
        </>
      }
      scripts={
        <>
          <ScrollRestoration />
          <Scripts />
        </>
      }
    >
      {/* The seal sprite: one definition per document, every <Seal> a <use>. */}
      <SealDefs />
      {children}
    </DocumentShell>
  );
}

export default function App() {
  return <Outlet />;
}

export function ErrorBoundary({ error }: Route.ErrorBoundaryProps) {
  let title: string = rootStrings.errorTitle;
  let details: string = rootStrings.errorMessage;
  let stack: string | undefined;

  if (isRouteErrorResponse(error)) {
    title = error.status === 404 ? rootStrings.notFoundTitle : rootStrings.errorTitle;
    details =
      error.status === 404
        ? rootStrings.notFoundMessage
        : error.statusText || rootStrings.errorMessage;
  } else if (import.meta.env.DEV && error && error instanceof Error) {
    details = error.message;
    stack = error.stack;
  }

  return (
    <main id="main" className="mx-auto max-w-content px-4 pt-16 pb-10">
      <h1 className="text-h1 font-bold text-ink">{title}</h1>
      <p className="mt-2 text-body text-ink-muted">{details}</p>
      {stack && (
        <pre className="mt-4 w-full overflow-x-auto border border-frame bg-paper-tint p-4">
          <code className="font-sans-latin text-meta">{stack}</code>
        </pre>
      )}
    </main>
  );
}
