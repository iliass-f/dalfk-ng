import type { ReactNode } from "react";

import { cx } from "../../lib/cx";
import { PriceTag } from "../PriceTag/PriceTag";
import { Seal } from "../Seal/Seal";
import { StockChip } from "../StockChip/StockChip";
import type { StockState } from "../StockChip/StockChip";
import { bookCardStrings } from "./strings";

export interface BookCardProps {
  href: string;
  title: string;
  /** BCP-47 language of the title; French titles render LTR and unclipped. */
  titleLang?: string;
  author: string;
  authorLang?: string;
  coverSrc?: string;
  /** Fixed retail price in integer centimes. */
  priceCentimes: number;
  stock: StockState;
  /** e.g. «الطبعة 2024» — only when the edition is not the obvious one. */
  editionBadge?: ReactNode;
  /** A «جديد» flag for shelf entries. */
  isNew?: boolean;
  /** Above-the-fold cards skip lazy loading. */
  priority?: boolean;
  /**
   * An optional card action (Story 5.4's add-to-cart button). Kept as a slot
   * so the kit stays store-free and every app supplies its own behaviour.
   */
  action?: ReactNode;
  className?: string;
}

/**
 * Cover-as-hero catalog card. Flat and bordered, never elevated. Carries the
 * honest stock chip and the fixed price; French titles keep their own script
 * and are never truncated mid-word.
 */
export function BookCard({
  href,
  title,
  titleLang = "ar",
  author,
  authorLang = "ar",
  coverSrc,
  priceCentimes,
  stock,
  editionBadge,
  isNew,
  priority,
  action,
  className,
}: BookCardProps) {
  const titleDir = titleLang === "ar" ? "rtl" : "ltr";
  const authorDir = authorLang === "ar" ? "rtl" : "ltr";
  const dimmed = stock.state === "out-of-print";

  return (
    <article
      className={cx(
        "flex h-full flex-col border border-frame bg-paper",
        className,
      )}
    >
      <a
        href={href}
        aria-label={title}
        className="relative block bg-paper-tint"
        tabIndex={-1}
      >
        <div className="relative aspect-[2/3] overflow-hidden">
          {coverSrc ? (
            <img
              src={coverSrc}
              alt=""
              width={600}
              height={900}
              loading={priority ? "eager" : "lazy"}
              decoding="async"
              fetchPriority={priority ? "high" : "auto"}
              className={cx(
                "size-full object-cover",
                dimmed && "opacity-60",
              )}
            />
          ) : (
            <div
              role="img"
              aria-label={bookCardStrings.coverPlaceholder}
              className="flex size-full items-center justify-center"
            >
              <Seal size={40} monochrome />
            </div>
          )}
          {isNew && (
            <span className="absolute start-2 top-2 border border-brand-100 bg-brand-50 px-2 py-0.5 font-sans-ar text-label font-semibold text-brand-900">
              {bookCardStrings.newFlag}
            </span>
          )}
        </div>
      </a>

      <div className="flex flex-1 flex-col gap-2 p-3">
        <h3 className="font-naskh text-h3 font-bold text-ink">
          <a
            href={href}
            lang={titleLang}
            dir={titleDir}
            className="line-clamp-2 underline-offset-2 hover:text-brand-700 hover:underline"
          >
            {title}
          </a>
        </h3>
        <p
          lang={authorLang}
          dir={authorDir}
          className="font-sans-ar text-meta text-ink-muted"
        >
          {author}
        </p>

        <div className="mt-auto flex flex-wrap items-center justify-between gap-2 pt-1">
          <StockChip {...stock} />
          <PriceTag centimes={priceCentimes} size="sm" />
        </div>

        {action && <div className="mt-2">{action}</div>}

        {editionBadge && (
          <p className="font-sans-ar text-micro text-ink-faint">
            {editionBadge}
          </p>
        )}
      </div>
    </article>
  );
}
