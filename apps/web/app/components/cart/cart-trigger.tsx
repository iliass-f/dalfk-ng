import { toArabicDigits } from "~/lib/format";
import { cartStrings } from "./cart.strings";

export interface CartTriggerProps {
  count: number;
  /** False during the prerender and until the persisted tray is read. */
  hydrated: boolean;
  onOpen: () => void;
}

function CartIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      className="size-5 shrink-0"
      aria-hidden="true"
      focusable="false"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M6 8h12l-1 12H7L6 8Z" />
      <path d="M9 8V6a3 3 0 0 1 6 0v2" />
    </svg>
  );
}

/**
 * The header's cart entrance (Story 5.4).
 *
 * The count is a polite live region, so adding a book is announced without
 * stealing focus. Before hydration the trigger renders with no number: the
 * prerendered header is identical on the server and in the browser, and the
 * persisted tray is read after first paint (NFR-16).
 */
export function CartTrigger({ count, hydrated, onOpen }: CartTriggerProps) {
  const showCount = hydrated && count > 0;

  return (
    <>
      <button
        type="button"
        onClick={onOpen}
        aria-label={cartStrings.triggerAria}
        className="inline-flex min-h-11 min-w-11 items-center gap-2 border border-frame px-2 font-sans-ar text-meta font-semibold text-brand-900 hover:border-brand-500 hover:text-brand-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus sm:px-3"
      >
        <CartIcon />
        <span className="hidden sm:inline">{cartStrings.trigger}</span>
        {showCount && (
          <span
            aria-hidden="true"
            data-cart-count
            className="inline-flex min-w-6 items-center justify-center border border-brand-500 bg-brand-50 px-1 text-label text-brand-900"
          >
            {toArabicDigits(count)}
          </span>
        )}
      </button>
      <span
        role="status"
        aria-live="polite"
        aria-atomic="true"
        className="sr-only"
      >
        {showCount ? cartStrings.announcement(count) : ""}
      </span>
    </>
  );
}
