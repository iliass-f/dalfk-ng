import { useId, useRef } from "react";

import { searchStrings } from "./search.strings";

/**
 * The header search entry (Story 1.9).
 *
 * A native `<details>` gives a no-JavaScript full-width expansion on tap: the
 * summary is a 44px search affordance in the nav row, and the form overlays
 * below the masthead rather than reflowing the page — the book page's above-
 * the-fold contract is untouched. Submitting is a plain GET to `/search`, so
 * the query is shareable and crawlable in the URL.
 */
export function SearchField() {
  const inputId = useId();
  const inputRef = useRef<HTMLInputElement>(null);

  return (
    <details
      className="relative"
      // Progressive enhancement: without JavaScript the native disclosure
      // still opens the form; with it, opening lands the caret in the field.
      onToggle={(event) => {
        if (event.currentTarget.open) inputRef.current?.focus();
      }}
    >
      <summary
        aria-label={searchStrings.open}
        className="flex min-h-11 min-w-11 cursor-pointer list-none items-center justify-center border border-frame text-ink hover:border-brand-500 hover:text-brand-700 [&::-webkit-details-marker]:hidden"
      >
        <svg
          viewBox="0 0 20 20"
          className="size-5"
          aria-hidden="true"
          focusable="false"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinecap="round"
        >
          <circle cx="8.5" cy="8.5" r="5.25" />
          <path d="m12.5 12.5 3.75 3.75" />
        </svg>
      </summary>

      <form
        action="/search"
        method="get"
        role="search"
        aria-label={searchStrings.label}
        className="absolute end-0 top-full z-50 mt-2 w-[calc(100vw-2rem)] max-w-sm border border-frame bg-paper p-2"
      >
        <label htmlFor={inputId} className="sr-only">
          {searchStrings.label}
        </label>
        <div className="flex items-stretch gap-2">
          <input
            ref={inputRef}
            id={inputId}
            name="q"
            type="search"
            dir="auto"
            enterKeyHint="search"
            placeholder={searchStrings.placeholder}
            className="min-h-11 w-full min-w-0 border border-frame bg-paper px-3 font-sans-ar text-body text-ink placeholder:text-ink-faint"
          />
          <button
            type="submit"
            className="min-h-11 shrink-0 border border-brand-700 bg-brand-700 px-4 font-sans-ar text-label font-semibold text-paper hover:bg-brand-900"
          >
            {searchStrings.submit}
          </button>
        </div>
      </form>
    </details>
  );
}
