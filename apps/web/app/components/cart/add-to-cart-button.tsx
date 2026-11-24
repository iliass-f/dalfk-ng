import { useCartStore } from "./cart-store";
import { cartStrings } from "./cart.strings";

export interface AddToCartItem {
  slug: string;
  title: string;
  coverUrl: string | null;
  /** Fixed retail price in integer centimes, as the card showed it. */
  priceCentimes: number;
}

export interface AddToCartButtonProps {
  item: AddToCartItem;
  className?: string;
}

/**
 * The catalog card's order action (Story 5.4).
 *
 * A native button, not a link: it joins the tray and keeps the visitor on the
 * listing. The accessible name names the book and the outcome («أضف «…» إلى
 * السلة»), and the header's live region announces the new count.
 */
export function AddToCartButton({ item, className }: AddToCartButtonProps) {
  const addItem = useCartStore((state) => state.addItem);

  return (
    <button
      type="button"
      aria-label={cartStrings.addAria(item.title)}
      onClick={() =>
        addItem({
          slug: item.slug,
          title: item.title,
          coverUrl: item.coverUrl,
          unitPriceCentimes: item.priceCentimes,
        })
      }
      className={`flex min-h-11 w-full items-center justify-center border border-brand-500 px-3 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50 active:bg-brand-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus ${className ?? ""}`}
    >
      {cartStrings.addLabel}
    </button>
  );
}
