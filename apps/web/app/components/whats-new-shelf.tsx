import { BookCard } from "@dalfk/ui";

import { formatArabicDate, toArabicDigits } from "~/lib/format";
import type {
  WhatsNewEntry,
  WhatsNewKind,
  WhatsNewPayload,
} from "~/lib/listing-types";
import { bookCardStock, editionBadge } from "./book-grid";
import { whatsNewStrings } from "./whats-new-shelf.strings";

const kindLabels: Record<WhatsNewKind, string> = {
  "new-edition": whatsNewStrings.newEdition,
  restock: whatsNewStrings.restock,
};

/**
 * The dated what's-new shelf (Story 1.10 / FR-32).
 *
 * The server has already bounded the entries to 30 days, newest first, one per
 * book, and pointed each at its current edition — this component only lays
 * them out. The 2/3/4-up grid matches the catalog's responsive discipline,
 * and the dated line is the honest record of why the book is here.
 */
export function WhatsNewShelf({ payload }: { payload: WhatsNewPayload }) {
  return (
    <section
      id="whats-new"
      aria-labelledby="whats-new-heading"
      className="mt-10"
    >
      <div className="flex flex-wrap items-end justify-between gap-2 border-t border-frame pt-6">
        <div>
          <h2
            id="whats-new-heading"
            className="font-naskh text-h1 font-bold text-brand-900"
          >
            {whatsNewStrings.title}
          </h2>
          <p className="mt-1 max-w-prose font-sans-ar text-meta text-ink-muted">
            {whatsNewStrings.intro}
          </p>
        </div>
        <p className="font-sans-ar text-micro text-ink-faint">
          {whatsNewStrings.window(toArabicDigits(payload.windowDays))}
        </p>
      </div>

      {payload.entries.length === 0 ? (
        <div
          role="status"
          className="mt-6 border border-frame bg-paper-tint p-6"
        >
          <p className="font-sans-ar text-body text-ink-muted">
            {whatsNewStrings.empty}
          </p>
          <a
            href="/catalog"
            className="mt-4 inline-flex min-h-11 items-center border border-brand-700 px-4 font-sans-ar text-label font-semibold text-brand-700 hover:bg-brand-50"
          >
            {whatsNewStrings.browse}
          </a>
        </div>
      ) : (
        <ul className="mt-6 grid grid-cols-2 gap-x-6 gap-y-8 sm:grid-cols-3 lg:grid-cols-4">
          {payload.entries.map((entry, index) => (
            <ShelfEntry key={`${entry.book.slug}-${entry.date}`} entry={entry} priority={index < 4} />
          ))}
        </ul>
      )}
    </section>
  );
}

function ShelfEntry({
  entry,
  priority,
}: {
  entry: WhatsNewEntry;
  priority: boolean;
}) {
  const date = formatArabicDate(entry.date);
  const label = kindLabels[entry.kind];

  return (
    <li>
      <p
        className="mb-2 font-sans-ar text-micro text-ink-faint"
        aria-label={whatsNewStrings.entryAria(entry.book.titleAr, label, date)}
      >
        <time dateTime={entry.date}>{date}</time>
        <span aria-hidden="true"> · </span>
        <span>{label}</span>
      </p>
      <BookCard
        href={entry.book.url}
        title={entry.book.titleAr}
        author={entry.book.authorLine}
        coverSrc={entry.book.coverUrl ?? undefined}
        priceCentimes={entry.book.priceCentimes}
        stock={bookCardStock(entry.book)}
        editionBadge={editionBadge(entry.book.editionNumber)}
        isNew={entry.kind === "new-edition"}
        priority={priority}
      />
    </li>
  );
}
