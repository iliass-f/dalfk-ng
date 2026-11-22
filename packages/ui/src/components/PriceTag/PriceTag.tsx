import { cx } from "../../lib/cx";
import { priceTagStrings } from "./strings";

export interface PriceTagProps {
  /** Fixed retail price in integer centimes (e.g. 7000 → «70,00 د.م.»). */
  centimes: number;
  size?: "md" | "sm";
  className?: string;
}

/**
 * Format centimes as Moroccan dirhams with a comma decimal separator, the
 * legacy badge's familiar shape (70,00 د.م.). Values are clamped rather than
 * allowed to render NaN or a negative price on a public page.
 */
export function formatPrice(centimes: number): string {
  const safe = Number.isFinite(centimes) ? Math.max(0, Math.round(centimes)) : 0;
  return (safe / 100).toFixed(2).replace(".", ",");
}

/** The legacy price badge, fixed and plain: no "price on request". */
export function PriceTag({ centimes, size = "md", className }: PriceTagProps) {
  const amount = formatPrice(centimes);

  return (
    <span
      className={cx(
        "inline-flex items-baseline gap-1 font-sans-ar font-semibold text-brand-900",
        size === "md" ? "text-body-lg" : "text-meta",
        className,
      )}
      aria-label={priceTagStrings.accessible(amount)}
    >
      <span aria-hidden="true" dir="ltr" className="font-sans-latin">
        {amount}
      </span>
      <span aria-hidden="true" className="text-label">
        {priceTagStrings.currency}
      </span>
    </span>
  );
}
