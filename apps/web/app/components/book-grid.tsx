import { BookCard, type StockState } from "@dalfk/ui";

import type { BookCardPayload } from "~/lib/listing-types";
import { AddToCartButton } from "./cart/add-to-cart-button";
import { bookGridStrings } from "./book-grid.strings";

export interface BookGridProps {
  items: BookCardPayload[];
  /** Above-the-fold cards eager-load their cover. */
  priorityCount?: number;
  /** Author pages list each work's published editions beneath its card. */
  showEditions?: boolean;
}

const nextStepClass = "font-sans-ar text-label text-ink-faint";

export function bookCardStock(item: BookCardPayload): StockState {
  if (item.stockState === "available") {
    return { state: "available" };
  }
  if (item.stockState === "on-order") {
    return {
      state: "on-order",
      nextStep: <span className={nextStepClass}>{bookGridStrings.orderByPhone}</span>,
    };
  }
  if (item.successorUrl) {
    return { state: "out-of-print", successorHref: item.successorUrl };
  }
  return {
    state: "out-of-print",
    nextStep: <span className={nextStepClass}>{bookGridStrings.unavailable}</span>,
  };
}

export function editionBadge(editionNumber: number): string | undefined {
  return editionNumber > 1
    ? bookGridStrings.edition(editionNumber)
    : undefined;
}

/**
 * The catalog grid: 2-up at 360px, 3-up at 640px (24px gutters), 4-up at
 * 1024px+ inside the 1200px content cap. Each card carries its honest stock
 * chip and fixed price; an out-of-print card links to its successor when one
 * exists (never a dead chip). Orderable cards carry the tray action (Story
 * 5.4) — an unavailable book never offers an add it cannot honour.
 */
export function BookGrid({
  items,
  priorityCount = 0,
  showEditions = false,
}: BookGridProps) {
  return (
    <ul className="grid grid-cols-2 gap-x-6 gap-y-8 sm:grid-cols-3 lg:grid-cols-4">
      {items.map((item, index) => (
        <li key={item.slug}>
          <BookCard
            href={item.url}
            title={item.titleAr}
            author={item.authorLine}
            coverSrc={item.coverUrl ?? undefined}
            priceCentimes={item.priceCentimes}
            stock={bookCardStock(item)}
            editionBadge={editionBadge(item.editionNumber)}
            priority={index < priorityCount}
            action={
              item.stockState === "available" || item.stockState === "on-order" ? (
                <AddToCartButton
                  item={{
                    slug: item.slug,
                    title: item.titleAr,
                    coverUrl: item.coverUrl,
                    priceCentimes: item.priceCentimes,
                  }}
                />
              ) : undefined
            }
          />
          {showEditions && item.editions.length > 0 && (
            <ul
              aria-label={bookGridStrings.editionsLabel}
              className="mt-2 flex flex-wrap gap-x-3 gap-y-1 font-sans-ar text-micro text-ink-faint"
            >
              {item.editions.map((edition) => (
                <li key={edition.slug}>
                  <a
                    href={edition.url}
                    aria-current={edition.isCurrent ? "page" : undefined}
                    aria-label={bookGridStrings.editionLinkAria(
                      edition.editionNumber,
                      edition.isCurrent,
                    )}
                    className={
                      edition.isCurrent
                        ? "font-semibold text-brand-700 underline underline-offset-2"
                        : "underline underline-offset-2 hover:text-brand-700"
                    }
                  >
                    {bookGridStrings.edition(edition.editionNumber)}
                  </a>
                </li>
              ))}
            </ul>
          )}
        </li>
      ))}
    </ul>
  );
}
