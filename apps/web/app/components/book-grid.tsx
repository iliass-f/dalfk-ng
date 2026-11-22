import { BookCard, type StockState } from "@dalfk/ui";

import type { BookCardPayload } from "~/lib/listing-types";
import { bookGridStrings } from "./book-grid.strings";

export interface BookGridProps {
  items: BookCardPayload[];
  /** Above-the-fold cards eager-load their cover. */
  priorityCount?: number;
}

const nextStepClass = "font-sans-ar text-label text-ink-faint";

function stockProps(item: BookCardPayload): StockState {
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

function editionBadge(editionNumber: number): string | undefined {
  return editionNumber > 1
    ? bookGridStrings.edition(editionNumber)
    : undefined;
}

/**
 * The catalog grid: 2-up at 360px, 3-up at 640px (24px gutters), 4-up at
 * 1024px+ inside the 1200px content cap. Each card carries its honest stock
 * chip and fixed price; an out-of-print card links to its successor when one
 * exists (never a dead chip).
 */
export function BookGrid({ items, priorityCount = 0 }: BookGridProps) {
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
            stock={stockProps(item)}
            editionBadge={editionBadge(item.editionNumber)}
            priority={index < priorityCount}
          />
        </li>
      ))}
    </ul>
  );
}
