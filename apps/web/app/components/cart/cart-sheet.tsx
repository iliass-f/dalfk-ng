import { PriceTag, Seal } from "@dalfk/ui";
import { useRef } from "react";
import type { TouchEvent } from "react";

import { toArabicDigits } from "~/lib/format";
import { useModalDialog } from "../use-modal-dialog";
import {
  cartCount,
  cartTotalCentimes,
  useCartStore,
  type CartItem,
} from "./cart-store";
import { cartStrings } from "./cart.strings";

export interface CartSheetHandlers {
  onClose: () => void;
  onDecrease: (slug: string) => void;
  onIncrease: (slug: string) => void;
  onRemove: (slug: string) => void;
}

export interface CartSheetContentProps extends CartSheetHandlers {
  items: CartItem[];
  titleId?: string;
}

const primaryActionClass =
  "flex min-h-14 items-center justify-center bg-brand-500 px-4 font-sans-ar text-body font-semibold text-paper hover:bg-brand-700 active:bg-brand-900";
const secondaryActionClass =
  "flex min-h-11 items-center justify-center border border-brand-500 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50";
const iconControlClass =
  "flex size-11 items-center justify-center font-sans-latin text-body text-ink hover:text-brand-700 disabled:text-ink-faint";

function EmptyCart() {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-3 px-6 py-10 text-center">
      <p className="font-naskh text-h3 font-bold text-ink">{cartStrings.empty}</p>
      <p className="max-w-[28ch] font-sans-ar text-meta text-ink-muted">
        {cartStrings.emptyHint}
      </p>
      <a
        href="/catalog"
        // First meaningful control in the empty tray (UX-DR13).
        autoFocus
        className={`${secondaryActionClass} mt-2`}
      >
        {cartStrings.browse}
      </a>
    </div>
  );
}

function CartLine({
  line,
  first,
  handlers,
}: {
  line: CartItem;
  first: boolean;
  handlers: CartSheetHandlers;
}) {
  return (
    <li className="flex gap-3 border-b border-frame py-3 last:border-b-0">
      <div className="w-14 shrink-0 bg-paper-tint">
        {line.coverUrl ? (
          <img
            src={line.coverUrl}
            alt={cartStrings.coverAlt(line.title)}
            width={80}
            height={120}
            loading="lazy"
            decoding="async"
            className="aspect-[2/3] w-full object-cover"
          />
        ) : (
          <div
            role="img"
            aria-label={cartStrings.coverAlt(line.title)}
            className="flex aspect-[2/3] w-full items-center justify-center"
          >
            <Seal size={24} monochrome />
          </div>
        )}
      </div>

      <div className="flex min-w-0 flex-1 flex-col gap-2">
        <p className="font-naskh text-label font-bold text-ink">{line.title}</p>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center border border-frame">
            <button
              type="button"
              aria-label={cartStrings.decrease(line.title)}
              disabled={line.quantity <= 1}
              onClick={() => handlers.onDecrease(line.slug)}
              className={iconControlClass}
            >
              −
            </button>
            <span className="min-w-8 border-x border-frame px-1 text-center font-sans-ar text-label text-ink">
              <span className="sr-only">{cartStrings.quantity}</span>
              {toArabicDigits(line.quantity)}
            </span>
            <button
              type="button"
              // The first line's stepper is the sheet's first meaningful control.
              autoFocus={first}
              aria-label={cartStrings.increase(line.title)}
              onClick={() => handlers.onIncrease(line.slug)}
              className={iconControlClass}
            >
              +
            </button>
          </div>
          <PriceTag
            centimes={line.quantity * line.unitPriceCentimes}
            size="sm"
          />
        </div>

        <button
          type="button"
          aria-label={cartStrings.remove(line.title)}
          onClick={() => handlers.onRemove(line.slug)}
          className="min-h-11 self-start font-sans-ar text-label text-ink-muted underline underline-offset-2 hover:text-brand-700"
        >
          {cartStrings.removeLabel}
        </button>
      </div>
    </li>
  );
}

/**
 * The tray's body, presentational and store-free so it can be rendered
 * statically (the no-hydration contract) and read by Story 5.5's checkout.
 */
export function CartSheetContent({
  items,
  titleId = "cart-sheet-title",
  onClose,
  onDecrease,
  onIncrease,
  onRemove,
}: CartSheetContentProps) {
  const handlers = { onClose, onDecrease, onIncrease, onRemove };
  const total = cartTotalCentimes(items);

  return (
    <div className="flex h-full flex-col">
      <header className="border-b border-frame px-4 py-3">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h2
              id={titleId}
              className="font-naskh text-h2 font-bold text-brand-900"
            >
              {cartStrings.sheetTitle}
            </h2>
            <p className="font-sans-ar text-meta text-ink-muted">
              {cartStrings.sheetCount(cartCount(items))}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={cartStrings.sheetClose}
            className="flex size-11 items-center justify-center border border-frame font-sans-latin text-body text-ink hover:border-brand-500 hover:text-brand-700"
          >
            ✕
          </button>
        </div>
      </header>

      {items.length === 0 ? (
        <EmptyCart />
      ) : (
        <>
          <ul className="flex-1 overflow-y-auto px-4">
            {items.map((line, index) => (
              <CartLine
                key={line.slug}
                line={line}
                first={index === 0}
                handlers={handlers}
              />
            ))}
          </ul>

          <footer className="border-t border-frame px-4 py-3">
            <p
              aria-live="polite"
              aria-atomic="true"
              className="flex items-baseline justify-between gap-3"
            >
              <span className="font-sans-ar text-meta font-semibold text-ink">
                {cartStrings.total}
              </span>
              <PriceTag centimes={total} />
            </p>
            <a href="/checkout" className={`${primaryActionClass} mt-3`}>
              {cartStrings.checkout}
            </a>
            <button
              type="button"
              onClick={onClose}
              className={`${secondaryActionClass} mt-2 w-full`}
            >
              {cartStrings.continueBrowsing}
            </button>
            <p className="mt-2 text-center font-sans-ar text-micro text-ink-muted">
              {cartStrings.checkoutNote}
            </p>
          </footer>
        </>
      )}
    </div>
  );
}

/**
 * The cart sheet (Story 5.4): the WCAG dialog pattern — `aria-modal`, focus
 * trapped by a native modal `<dialog>`, Escape/backdrop/swipe-down close, and
 * exact focus/scroll restoration through the shared hook. Mobile is the ~85%
 * bottom drawer; from `md` it docks as the inline-end side sheet without
 * changing the DOM.
 */
export function CartSheet({ onClose }: { onClose: () => void }) {
  const items = useCartStore((state) => state.items);
  const removeItem = useCartStore((state) => state.removeItem);
  const setQuantity = useCartStore((state) => state.setQuantity);
  const { dialogRef, handleCancel } = useModalDialog(onClose);
  const titleId = "cart-sheet-title";
  const swipeStart = useRef<number | null>(null);

  const handleTouchStart = (event: TouchEvent<HTMLDivElement>) => {
    swipeStart.current = event.touches[0]?.clientY ?? null;
  };
  const handleTouchEnd = (event: TouchEvent<HTMLDivElement>) => {
    const start = swipeStart.current;
    swipeStart.current = null;
    if (start === null) {
      return;
    }
    const end = event.changedTouches[0]?.clientY ?? start;
    if (end - start > 60) {
      onClose();
    }
  };

  return (
    <dialog
      ref={dialogRef}
      onCancel={handleCancel}
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
      aria-modal="true"
      aria-labelledby={titleId}
      data-cart-sheet
      className="inset-x-0 bottom-0 m-0 h-[85dvh] max-h-none w-full max-w-none border-0 border-t border-frame bg-paper p-0 text-ink backdrop:bg-ink/50 md:inset-y-0 md:end-0 md:start-auto md:h-dvh md:w-[24rem] md:border-s md:border-t-0"
    >
      <div
        onTouchStart={handleTouchStart}
        onTouchEnd={handleTouchEnd}
        className="flex h-full flex-col"
      >
        <div aria-hidden="true" className="pt-2 md:hidden">
          <div className="mx-auto h-1 w-12 bg-frame" />
        </div>
        <CartSheetContent
          items={items}
          titleId={titleId}
          onClose={onClose}
          onDecrease={(slug) => {
            const line = items.find((item) => item.slug === slug);
            if (line) {
              setQuantity(slug, line.quantity - 1);
            }
          }}
          onIncrease={(slug) => {
            const line = items.find((item) => item.slug === slug);
            if (line) {
              setQuantity(slug, line.quantity + 1);
            }
          }}
          onRemove={removeItem}
        />
      </div>
    </dialog>
  );
}
