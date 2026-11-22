import type { ReactNode } from "react";

import { rootStrings } from "./strings";

/**
 * The first focusable element in the document: a skip link that becomes
 * visible on focus and jumps to `<main id="main">`. Logical insets keep it on
 * the correct side in RTL.
 */
export function SkipLink() {
  return (
    <a
      href="#main"
      className="sr-only focus:not-sr-only focus:absolute focus:start-2 focus:top-2 focus:z-50 focus:border focus:border-ink focus:bg-paper focus:px-3 focus:py-2 focus:font-sans-ar focus:text-body focus:text-ink"
    >
      {rootStrings.skipToContent}
    </a>
  );
}

export interface DocumentShellProps {
  /** Meta/Links output for the head. */
  head?: ReactNode;
  /** ScrollRestoration/Scripts output. */
  scripts?: ReactNode;
  children: ReactNode;
}

/**
 * The RTL document shell. Kept separate from the router `Layout` so the
 * language, direction, skip link and font-loading contract can be tested
 * without a router context.
 */
export function DocumentShell({
  head,
  scripts,
  children,
}: DocumentShellProps) {
  return (
    <html lang="ar" dir="rtl">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        {head}
      </head>
      <body className="min-h-dvh bg-paper font-naskh text-body text-ink antialiased">
        <SkipLink />
        {children}
        {scripts}
      </body>
    </html>
  );
}
