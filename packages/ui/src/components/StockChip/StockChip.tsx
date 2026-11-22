import type { ReactNode } from "react";

import { cx } from "../../lib/cx";
import { stockChipStrings } from "./strings";

/**
 * The honest stock states. Where a dead end would otherwise appear, the next
 * step is required at the type level: `on-order` needs a notify action,
 * `out-of-print` needs a successor path. The built-in variants own their
 * Arabic labels; the custom variants let the book page supply a successor
 * label from its own record.
 */
export type StockState =
  | { state: "available" }
  | { state: "on-order"; notifyHref: string }
  | { state: "on-order"; nextStep: ReactNode }
  | ({ state: "out-of-print"; successorLabel?: string } & (
      | { successorHref: string }
      | { nextStep: ReactNode }
    ));

export type StockChipProps = StockState & { className?: string };

const actionLinkClass =
  "inline-flex min-h-11 items-center font-sans-ar text-label font-semibold text-brand-700 underline underline-offset-2 hover:text-brand-900";

function CheckIcon() {
  return (
    <svg
      viewBox="0 0 16 16"
      className="size-4 shrink-0"
      aria-hidden="true"
      focusable="false"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M3.5 8.5 6.5 11.5 12.5 4.5" />
    </svg>
  );
}

function ClockIcon() {
  return (
    <svg
      viewBox="0 0 16 16"
      className="size-4 shrink-0"
      aria-hidden="true"
      focusable="false"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <circle cx="8" cy="8" r="5.75" />
      <path d="M8 4.75V8l2.25 1.5" />
    </svg>
  );
}

function CrossIcon() {
  return (
    <svg
      viewBox="0 0 16 16"
      className="size-4 shrink-0"
      aria-hidden="true"
      focusable="false"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
    >
      <path d="m4.5 4.5 7 7m0-7-7 7" />
    </svg>
  );
}

/**
 * Three honest states — متوفر / متوفر طلبًا / نفدت. Icon + label always; the
 * hue is a reinforcement, never the signal. Out-of-print is outlined, the two
 * in-stock states are filled.
 */
export function StockChip(props: StockChipProps) {
  const { className } = props;

  const chipClass = cx(
    "inline-flex items-center gap-1.5 px-2 py-0.5 font-sans-ar text-label font-semibold",
    props.state === "available" && "bg-stock-available text-paper",
    props.state === "on-order" && "bg-stock-on-order text-paper",
    props.state === "out-of-print" &&
      "border border-stock-out bg-paper text-stock-out",
  );

  if (props.state === "available") {
    return (
      <span className={cx("inline-flex", className)}>
        <span className={chipClass}>
          <CheckIcon />
          <span aria-hidden="true">{stockChipStrings.available}</span>
          <span className="sr-only">{stockChipStrings.availableState}</span>
        </span>
      </span>
    );
  }

  if (props.state === "on-order") {
    return (
      <span className={cx("inline-flex flex-wrap items-center gap-2", className)}>
        <span className={chipClass}>
          <ClockIcon />
          <span aria-hidden="true">{stockChipStrings.onOrder}</span>
          <span className="sr-only">{stockChipStrings.onOrderState}</span>
        </span>
        {"nextStep" in props ? (
          props.nextStep
        ) : (
          <a
            href={props.notifyHref}
            aria-label={stockChipStrings.notifyAria}
            className={actionLinkClass}
          >
            {stockChipStrings.notify}
          </a>
        )}
      </span>
    );
  }

  const fullState = props.successorLabel
    ? stockChipStrings.outOfPrintWithSuccessor(props.successorLabel)
    : stockChipStrings.outOfPrintState;

  return (
    <span className={cx("inline-flex flex-wrap items-center gap-2", className)}>
      <span className={chipClass}>
        <CrossIcon />
        <span aria-hidden="true">{stockChipStrings.outOfPrint}</span>
        <span className="sr-only">{fullState}</span>
      </span>
      {"nextStep" in props ? (
        props.nextStep
      ) : (
        <a
          href={props.successorHref}
          aria-label={stockChipStrings.successorLinkAria}
          className={actionLinkClass}
        >
          {stockChipStrings.successorLink}
        </a>
      )}
    </span>
  );
}
