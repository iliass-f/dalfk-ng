import { useCallback, useEffect, useId, useState } from "react";

import { bookPageStrings } from "./book-page-view.strings";
import { useModalDialog } from "./use-modal-dialog";

export interface SummaryReaderProps {
  /** The already-watermarked PDF URL (never a source scan). */
  summaryUrl: string;
  title: string;
  onClose: () => void;
}

type ReaderState = "loading" | "ready" | "error";

const IFRAME_SANDBOX = "allow-scripts allow-same-origin";

/**
 * The look-inside reader (Story 1.7): the watermarked summary PDF at page 1,
 * rendered by the pinned pdf.js 2.16 viewer inside a sandboxed iframe.
 *
 * The iframe is same-origin so the legacy pdf.js build and its worker can
 * load from `/pdfjs/`; the `sandbox` attribute still denies forms, popups and
 * top navigation, and the site-wide CSP (script-src 'self', frame-src 'self',
 * worker-src 'self' blob:) is the policy for the embedded document. A HEAD
 * check gives a plain-language, phone-backed error instead of an unexplained
 * blank frame.
 */
export function SummaryReader({
  summaryUrl,
  title,
  onClose,
}: SummaryReaderProps) {
  const headingId = useId();
  const { dialogRef, handleCancel } = useModalDialog(onClose);
  const [state, setState] = useState<ReaderState>("loading");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let alive = true;
    setState("loading");

    fetch(summaryUrl, { method: "HEAD", cache: "no-store" })
      .then((response) => {
        if (alive) setState(response.ok ? "ready" : "error");
      })
      .catch(() => {
        if (alive) setState("error");
      });

    return () => {
      alive = false;
    };
  }, [summaryUrl, attempt]);

  const retry = useCallback(() => setAttempt((value) => value + 1), []);

  const source = `/summary-viewer.html?file=${encodeURIComponent(summaryUrl)}`;

  return (
    <dialog
      ref={dialogRef}
      role="dialog"
      aria-modal="true"
      aria-labelledby={headingId}
      onCancel={handleCancel}
      className="m-0 h-dvh max-h-none w-screen max-w-none bg-paper p-0 text-ink"
    >
      <div className="flex h-full flex-col">
        <header className="flex items-center gap-3 border-b border-frame px-4 py-3">
          <h2 id={headingId} className="font-naskh text-h2 font-bold text-brand-900">
            {title} — {bookPageStrings.summaryDialogLabel}
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="ms-auto min-h-11 border border-frame px-3 font-sans-ar text-label text-ink hover:border-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
          >
            {bookPageStrings.summaryClose}
          </button>
        </header>

        <div className="relative min-h-0 flex-1 bg-paper-tint">
          {state === "loading" && (
            <p
              role="status"
              className="absolute inset-x-0 top-1/2 text-center font-sans-ar text-body text-ink-muted"
            >
              {bookPageStrings.summaryLoading}
            </p>
          )}

          {state === "error" && (
            <div className="mx-auto max-w-prose px-4 py-10 text-center">
              <p className="font-sans-ar text-body text-ink">
                {bookPageStrings.lookInsideError}
              </p>
              <div className="mt-4 flex flex-wrap items-center justify-center gap-3">
                <button
                  type="button"
                  onClick={retry}
                  className="min-h-11 border border-brand-700 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50"
                >
                  {bookPageStrings.lookInsideRetry}
                </button>
                <a
                  href={bookPageStrings.phoneHref}
                  className="min-h-11 border border-frame px-4 font-sans-ar text-label text-ink underline-offset-2 hover:underline"
                >
                  {bookPageStrings.orCall}
                </a>
              </div>
            </div>
          )}

          {state === "ready" && (
            <iframe
              src={source}
              title={`${title} — ${bookPageStrings.summaryDialogLabel}`}
              sandbox={IFRAME_SANDBOX}
              referrerPolicy="no-referrer"
              loading="eager"
              className="size-full border-0"
            />
          )}
        </div>
      </div>
    </dialog>
  );
}
