import { RecordBlock } from "../RecordBlock/RecordBlock";
import { Seal } from "../Seal/Seal";
import { sealStrings } from "../Seal/strings";
import { editionPassportStrings } from "./strings";

interface PassportRecord {
  /** Edition number or ordinal, rendered as given (e.g. 3 or «الثالثة»). */
  editionNumber: number | string;
  /** Print date as it appears on the colophon (e.g. 2019 or «مارس 2019»). */
  printDate: number | string;
  pageCount?: number | string;
  isbn?: string;
  className?: string;
}

/**
 * Four states, each with its own truth:
 *  - `current`     — seal badge, no successor
 *  - `superseded`  — non-current badge, working one-hop successor link
 *  - `unlinked`    — successor relation missing: archive line, no anchor
 *  - `out-of-print`— no successor relation; the stock chip carries the state
 */
export type EditionPassportProps = PassportRecord &
  (
    | { state: "current" }
    | {
        state: "superseded";
        archiveYear?: number | string;
        successor: { editionNumber: number | string; href: string };
      }
    | { state: "unlinked"; archiveYear?: number | string }
    | { state: "out-of-print"; archiveYear?: number | string }
  );

function CurrentBadge() {
  return (
    <span className="inline-flex items-center gap-1.5 border border-brand-100 bg-brand-50 px-2 py-0.5">
      <Seal size={18} label={sealStrings.label} />
      <span className="font-sans-ar text-label font-semibold text-brand-900">
        {editionPassportStrings.currentBadge}
      </span>
    </span>
  );
}

function SupersededBadge() {
  return (
    <span className="inline-flex items-center gap-1.5 border border-stock-out px-2 py-0.5 font-sans-ar text-label font-semibold text-stock-out">
      {editionPassportStrings.supersededBadge}
    </span>
  );
}

/**
 * The moat made visible: an official-record block that states edition
 * currency, the record fields, the successor relationship, and — on a
 * superseded page — the dated archive line. The block is a real `<section>`
 * with a real heading, so a screen reader can navigate to it.
 */
export function EditionPassport(props: EditionPassportProps) {
  const {
    editionNumber,
    printDate,
    pageCount,
    isbn,
    state,
    className,
  } = props;

  const badge =
    state === "current" ? (
      <CurrentBadge />
    ) : state === "superseded" || state === "unlinked" ? (
      <SupersededBadge />
    ) : undefined;

  const archiveYear =
    state === "superseded" || state === "unlinked" || state === "out-of-print"
      ? props.archiveYear
      : undefined;

  return (
    <RecordBlock
      as="section"
      variant="authoritative"
      title={editionPassportStrings.title}
      headingLevel={2}
      action={badge}
      className={className}
      footer={
        archiveYear === undefined ? undefined : (
          <p className="font-sans-ar text-meta text-ink-muted">
            {editionPassportStrings.archiveLine(archiveYear)}
          </p>
        )
      }
    >
      <dl className="grid grid-cols-2 gap-x-4 gap-y-2 sm:grid-cols-4">
        <div>
          <dt className="font-sans-ar text-micro text-ink-faint">
            {editionPassportStrings.editionLabel}
          </dt>
          <dd className="font-sans-ar text-meta text-ink">{editionNumber}</dd>
        </div>
        <div>
          <dt className="font-sans-ar text-micro text-ink-faint">
            {editionPassportStrings.printDateLabel}
          </dt>
          <dd className="font-sans-ar text-meta text-ink">{printDate}</dd>
        </div>
        {pageCount !== undefined && (
          <div>
            <dt className="font-sans-ar text-micro text-ink-faint">
              {editionPassportStrings.pagesLabel}
            </dt>
            <dd className="font-sans-ar text-meta text-ink">
              {editionPassportStrings.pagesValue(pageCount)}
            </dd>
          </div>
        )}
        {isbn !== undefined && (
          <div>
            <dt className="font-sans-ar text-micro text-ink-faint">
              {editionPassportStrings.isbnLabel}
            </dt>
            <dd className="font-sans-latin text-meta text-ink" dir="ltr">
              {isbn}
            </dd>
          </div>
        )}
      </dl>

      {state === "superseded" && (
        <p className="mt-3">
          <a
            href={props.successor.href}
            aria-label={editionPassportStrings.successorLinkAria(
              props.successor.editionNumber,
            )}
            className="font-sans-ar text-meta font-semibold text-brand-700 underline underline-offset-2 hover:text-brand-900"
          >
            {editionPassportStrings.successorLink(props.successor.editionNumber)}
          </a>
        </p>
      )}
    </RecordBlock>
  );
}
