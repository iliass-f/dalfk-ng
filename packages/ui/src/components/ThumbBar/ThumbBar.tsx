import { cx } from "../../lib/cx";
import { thumbBarStrings } from "./strings";

export interface ThumbBarProps {
  /** Primary request path. */
  primaryHref: string;
  /** Defaults to «اطلبه الآن»; the accessible name is «اطلب هذا الكتاب». */
  primaryLabel?: string;
  /** «انظر داخله» — omitted when the book has no summary (no dead button). */
  secondaryHref?: string;
  secondaryLabel?: string;
  /**
   * Progressive enhancement (Story 5.4): with JavaScript the primary action
   * joins the cart; the `tel:` href stays the complete no-JS order path.
   */
  onPrimaryClick?: () => void;
  /** Progressive enhancement: open the in-page reader instead of the PDF. */
  onSecondaryClick?: () => void;
  /** Shop phone as `tel:` — the fallback that never needs JavaScript. */
  phoneHref?: string;
  /** WhatsApp tap-to-chat (`https://wa.me/...`). */
  whatsappHref?: string;
  /** Tablet-density action bar (48px targets instead of 56px). */
  compact?: boolean;
  /** Optional contract hook used by the book page's fold-contract suite. */
  fieldMarker?: string;
  className?: string;
}

/**
 * The order path in the thumb zone. Mobile: a fixed bottom bar pinned above the
 * home indicator with `env(safe-area-inset-bottom)`. Desktop: the same DOM
 * becomes a sticky action rail — reading order never changes.
 */
export function ThumbBar({
  primaryHref,
  primaryLabel,
  secondaryHref,
  secondaryLabel,
  onPrimaryClick,
  onSecondaryClick,
  phoneHref,
  whatsappHref,
  compact,
  fieldMarker,
  className,
}: ThumbBarProps) {
  return (
    <nav
      aria-label={thumbBarStrings.label}
      data-fr2-field={fieldMarker}
      className={cx(
        "z-40 border-t border-frame bg-paper",
        "fixed inset-x-0 bottom-0 px-4 pt-3",
        "md:sticky md:inset-x-auto md:bottom-auto md:top-4 md:w-64 md:border md:px-3",
        className,
      )}
      style={{ paddingBottom: "calc(0.75rem + env(safe-area-inset-bottom))" }}
    >
      <div className="mx-auto flex w-full max-w-content flex-col gap-2 md:mx-0 md:max-w-none">
        <a
          href={primaryHref}
          onClick={
            onPrimaryClick
              ? (event) => {
                  event.preventDefault();
                  onPrimaryClick();
                }
              : undefined
          }
          aria-label={thumbBarStrings.orderAria}
          className={cx(
            "flex w-full items-center justify-center bg-brand-500 px-4 font-sans-ar font-semibold text-paper",
            "hover:bg-brand-700 active:bg-brand-900",
            compact ? "min-h-12 text-label" : "min-h-14 text-body",
          )}
        >
          {primaryLabel ?? thumbBarStrings.orderLabel}
        </a>

        {(secondaryHref || phoneHref || whatsappHref) && (
          <div className="flex flex-wrap items-center justify-center gap-x-4 gap-y-1 md:flex-col md:items-stretch">
            {secondaryHref && (
              <a
                href={secondaryHref}
                onClick={
                  onSecondaryClick
                    ? (event) => {
                        event.preventDefault();
                        onSecondaryClick();
                      }
                    : undefined
                }
                className={cx(
                  "flex items-center justify-center border border-frame px-4 font-sans-ar font-semibold text-ink",
                  "hover:border-ink hover:text-brand-700",
                  compact ? "min-h-10 text-label" : "min-h-12 text-meta",
                )}
              >
                {secondaryLabel ?? thumbBarStrings.lookInside}
              </a>
            )}
            {whatsappHref && (
              <a
                href={whatsappHref}
                className="flex min-h-11 items-center justify-center font-sans-ar text-label text-brand-700 underline underline-offset-2"
              >
                {thumbBarStrings.whatsapp}
              </a>
            )}
            {phoneHref && (
              <a
                href={phoneHref}
                className="hidden min-h-11 items-center justify-center font-sans-ar text-label text-brand-700 underline underline-offset-2 md:flex"
              >
                {thumbBarStrings.phone}
              </a>
            )}
            {/*
             * The confirmation promise rides in the same row as the contact
             * links on phones (it stays visible without adding a third bar
             * row); the tablet/desktop rail stacks it beneath them.
             */}
            <p className="text-center font-sans-ar text-micro text-ink-muted md:text-start">
              {thumbBarStrings.note}
            </p>
          </div>
        )}

        {!(secondaryHref || phoneHref || whatsappHref) && (
          <p className="text-center font-sans-ar text-micro text-ink-muted md:text-start">
            {thumbBarStrings.note}
          </p>
        )}
      </div>
    </nav>
  );
}
