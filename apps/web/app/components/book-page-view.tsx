import {
  AttributionLine,
  EditionPassport,
  PriceTag,
  RecordBlock,
  Seal,
  StockChip,
  ThumbBar,
} from "@dalfk/ui";
import { useState } from "react";

import type { BookDetailPayload } from "~/lib/listing-types";
import { formatArabicDate } from "~/lib/format";
import { Breadcrumb } from "./breadcrumb";
import { bookPageStrings } from "./book-page-view.strings";
import { useCartStore } from "./cart/cart-store";
import { JacketPairViewer } from "./jacket-pair-viewer";
import { SummaryReader } from "./summary-reader";

export interface BookPageViewProps {
  book: BookDetailPayload;
}

/**
 * The FR-2 contract surface (Story 1.6, Direction 1 — «السجل الرسمي»).
 *
 * Four tiers in a fixed DOM order — Identity (cover, title, authors) →
 * Currency (edition, print date, Passport) → Facts (stock, price,
 * attribution) → Action (the ThumbBar). The 360px view uses the 2-up
 * micro-grid (cover | facts) so the answer survives the smallest reference
 * screen; the cover widens at 400px and the action bar becomes a sticky rail
 * at 1024px. The DOM never changes, so the mobile/desktop reading order is
 * identical and no breakpoint can hide a field the 360px view shows.
 *
 * Every one of the nine FR-2 fields carries a `data-fr2-field` hook; the
 * fold-contract suite asserts all nine exist, in reading order, in the
 * initial HTML.
 */
export function BookPageView({ book }: BookPageViewProps) {
  const printDate = book.printDate
    ? formatArabicDate(book.printDate)
    : bookPageStrings.noPrintDate;
  const whatsappHref = `${bookPageStrings.whatsappHref}?text=${encodeURIComponent(
    bookPageStrings.whatsappMessage(book.titleAr),
  )}`;
  const [jacketOpen, setJacketOpen] = useState(false);
  const [summaryOpen, setSummaryOpen] = useState(false);
  const addItem = useCartStore((state) => state.addItem);
  // An unavailable book never joins the tray; its Passport/successor carries
  // the honest next step instead.
  const canOrder =
    book.stockState === "available" || book.stockState === "on-order";
  const addToCart = canOrder
    ? () =>
        addItem({
          slug: book.slug,
          title: book.titleAr,
          coverUrl: book.coverUrl,
          unitPriceCentimes: book.priceCentimes,
        })
    : undefined;

  const coverArt = (
    <div className="relative aspect-[2/3] overflow-hidden border border-frame">
      {book.coverUrl ? (
        <img
          src={book.coverUrl}
          alt={bookPageStrings.coverAlt(book.titleAr)}
          width={320}
          height={480}
          loading="eager"
          decoding="async"
          fetchPriority="high"
          className="size-full object-cover"
        />
      ) : (
        <div
          role="img"
          aria-label={bookPageStrings.coverPlaceholder}
          className="flex size-full items-center justify-center"
        >
          <Seal size={40} monochrome />
        </div>
      )}
    </div>
  );

  return (
    <div className="mx-auto w-full max-w-content pb-36 md:pb-0">
      <Breadcrumb
        items={[
          { label: bookPageStrings.breadcrumbBooks, href: "/catalog" },
          ...(book.category
            ? [
                {
                  label: book.category.nameAr,
                  href: `/categories/${book.category.slug}`,
                },
              ]
            : []),
          { label: book.titleAr },
        ]}
      />

      <div className="lg:grid lg:grid-cols-[minmax(0,1fr)_18rem] lg:items-start lg:gap-8">
        <article aria-labelledby="book-title">
          <div className="grid grid-cols-[4.5rem_minmax(0,1fr)] gap-3 min-[500px]:grid-cols-[8rem_minmax(0,1fr)] min-[500px]:items-start sm:grid-cols-[9rem_minmax(0,1fr)] lg:grid-cols-[10rem_minmax(0,1fr)]">
            <div data-fr2-field="cover" className="w-full bg-paper-tint">
              {book.jacketShots.length > 0 ? (
                <button
                  type="button"
                  onClick={() => setJacketOpen(true)}
                  aria-label={bookPageStrings.jacketOpen(book.titleAr)}
                  className="block w-full p-0 text-start focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus"
                >
                  {coverArt}
                </button>
              ) : (
                coverArt
              )}
            </div>

            <div className="min-w-0">
              <h1
                id="book-title"
                data-fr2-field="title"
                className="font-naskh text-h1 font-bold text-brand-900 sm:text-display"
              >
                {book.titleAr}
              </h1>
              {book.titleFr && (
                <p
                  lang="fr"
                  dir="ltr"
                  className="font-sans-latin text-micro text-ink-faint sm:text-meta"
                >
                  {book.titleFr}
                </p>
              )}

              <p
                data-fr2-field="authors"
                className="mt-0.5 font-sans-ar text-meta text-ink-muted"
              >
                {book.authors.length > 0
                  ? book.authors.map((author, index) => (
                      <span key={author.slug}>
                        {index > 0 && "، "}
                        <a
                          href={`/authors/${author.slug}`}
                          className="underline-offset-2 hover:text-brand-700 hover:underline"
                        >
                          {author.nameAr}
                        </a>
                      </span>
                    ))
                  : bookPageStrings.noAuthor}
              </p>

              <p className="mt-0.5 flex flex-wrap items-center gap-x-3 font-sans-ar text-micro text-ink sm:text-meta">
                <span data-fr2-field="edition">
                  {bookPageStrings.edition(book.editionNumber)}
                </span>
                <span data-fr2-field="print-date">
                  {bookPageStrings.printDate(printDate)}
                </span>
              </p>

              <div className="mt-1.5 flex items-start gap-x-2 gap-y-1">
                <span data-fr2-field="stock" className="min-w-0 flex-1 sm:flex-none">
                  {renderStock(book)}
                </span>
                <span data-fr2-field="price" className="shrink-0">
                  <PriceTag centimes={book.priceCentimes} />
                </span>
              </div>
            </div>
          </div>

          <div data-fr2-field="attribution">
            <AttributionLine {...attributionProps(book)} className="mt-2" />
          </div>

          <EditionPassport
            {...passportProps(book, printDate)}
            className="book-passport mt-4"
          />

          {(book.dimensions.widthMm || book.dimensions.heightMm) && (
            <p className="mt-2 font-sans-ar text-meta text-ink-muted">
              {bookPageStrings.dimensionsLabel}:{" "}
              {bookPageStrings.dimensions(
                book.dimensions.widthMm ?? 0,
                book.dimensions.heightMm ?? 0,
              )}
            </p>
          )}

          {book.descriptionHtml && (
            <RecordBlock
              as="section"
              variant="tinted"
              title={bookPageStrings.descriptionTitle}
              titleId="book-description-heading"
              className="mt-6"
            >
              {/*
               * The HTML was sanitized server-side against the story's
               * allow-list; `.book-description` owns its RTL type scale and
               * 60–70ch measure, and no author style can escape it.
               */}
              <div
                className="book-description"
                dangerouslySetInnerHTML={{ __html: book.descriptionHtml }}
              />
              {book.summaryUrl && (
                <p className="mt-4">
                  <a
                    href={book.summaryUrl}
                    onClick={(event) => {
                      event.preventDefault();
                      setSummaryOpen(true);
                    }}
                    className="font-sans-ar text-meta font-semibold text-brand-700 underline underline-offset-2 hover:text-brand-900"
                  >
                    {bookPageStrings.lookInside}
                  </a>
                </p>
              )}
            </RecordBlock>
          )}
        </article>

        {/*
         * The order path is a request, never a payment: the shop's phone and
         * WhatsApp tap-to-chat, with plain confirmation language (DR-4).
         * Below md it is the fixed thumb bar; from lg it is the sticky rail.
         * «انظر داخله» appears only when a summary exists, and its href is the
         * watermarked PDF so it still works without JavaScript.
         */}
        <div className="print:hidden">
          <ThumbBar
            primaryHref={bookPageStrings.phoneHref}
            onPrimaryClick={addToCart}
            secondaryHref={book.summaryUrl ?? undefined}
            onSecondaryClick={
              book.summaryUrl ? () => setSummaryOpen(true) : undefined
            }
            phoneHref={bookPageStrings.phoneHref}
            whatsappHref={whatsappHref}
            fieldMarker="order"
            className="print:hidden"
          />
        </div>
      </div>

      {jacketOpen && book.jacketShots.length > 0 && (
        <JacketPairViewer
          shots={book.jacketShots}
          title={book.titleAr}
          onClose={() => setJacketOpen(false)}
        />
      )}

      {summaryOpen && book.summaryUrl && (
        <SummaryReader
          summaryUrl={book.summaryUrl}
          title={book.titleAr}
          onClose={() => setSummaryOpen(false)}
        />
      )}
    </div>
  );
}

function attributionProps(
  book: BookDetailPayload,
):
  | { kind: "published-by"; publisher?: string }
  | { kind: "distributed-for"; publisher: string }
  | { kind: "co-published"; publisher: string } {
  if (book.attributionKind === "distributed_for" && book.attributionName) {
    return { kind: "distributed-for", publisher: book.attributionName };
  }
  if (book.attributionKind === "co_published" && book.attributionName) {
    return { kind: "co-published", publisher: book.attributionName };
  }
  return { kind: "published-by" };
}

function renderStock(book: BookDetailPayload) {
  const phoneFallback = (
    <a
      href={bookPageStrings.phoneHref}
      className="font-sans-ar text-label text-brand-700 underline underline-offset-2"
    >
      {bookPageStrings.askAvailability}
    </a>
  );

  if (book.stockState === "available") {
    return <StockChip state="available" />;
  }
  if (book.stockState === "on-order") {
    return <StockChip state="on-order" nextStep={phoneFallback} />;
  }
  if (book.stockState === "out-of-print") {
    if (book.successor) {
      return (
        <StockChip
          state="out-of-print"
          successorLabel={bookPageStrings.successorLabel(
            book.successor.editionNumber,
          )}
          successorHref={book.successor.url}
        />
      );
    }
    return (
      <StockChip
        state="out-of-print"
        nextStep={
          <span className="font-sans-ar text-label text-ink-faint">
            {bookPageStrings.unavailable}
          </span>
        }
      />
    );
  }
  // The neutral draft state must never masquerade as one of the three honest
  // public states; say so plainly and point at the phone.
  return (
    <span className="inline-flex flex-wrap items-center gap-2 font-sans-ar text-label font-semibold text-ink-muted">
      <span className="border border-frame px-2 py-0.5">
        {bookPageStrings.stockUnknown}
      </span>
      <span className="text-ink-faint">{bookPageStrings.stockUnknownNext}</span>
    </span>
  );
}

function passportProps(
  book: BookDetailPayload,
  printDate: string,
): Parameters<typeof EditionPassport>[0] {
  const base = {
    editionNumber: book.editionNumber,
    printDate,
    ...(book.pageCount !== null && book.pageCount !== undefined
      ? { pageCount: book.pageCount }
      : {}),
    ...(book.isbn ? { isbn: book.isbn } : {}),
  } as const;

  if (book.passportState === "current") {
    return { ...base, state: "current" };
  }

  if (book.passportState === "superseded" && book.successor) {
    return {
      ...base,
      state: "superseded",
      ...(book.archiveYear !== null
        ? { archiveYear: book.archiveYear }
        : {}),
      successor: {
        editionNumber: book.successor.editionNumber,
        href: book.successor.url,
      },
    };
  }

  if (book.passportState === "superseded") {
    // Defensive: the API should always pair a superseded state with a
    // successor, but never render a broken anchor if it does not.
    return {
      ...base,
      state: "unlinked",
      ...(book.archiveYear !== null
        ? { archiveYear: book.archiveYear }
        : {}),
    };
  }

  return {
    ...base,
    state: book.passportState,
    ...(book.archiveYear !== null ? { archiveYear: book.archiveYear } : {}),
  };
}
