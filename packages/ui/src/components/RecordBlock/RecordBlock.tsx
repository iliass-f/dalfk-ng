import type { ReactNode } from "react";
import { useId } from "react";

import { cx } from "../../lib/cx";

export type RecordBlockVariant =
  | "plain"
  | "authoritative"
  | "tinted"
  | "flush";

export interface RecordBlockProps {
  /**
   * Semantic element choice. A record is a `<section>` by default; a titled
   * card that stands on its own is an `<article>`.
   */
  as?: "section" | "article" | "div";
  /**
   * `authoritative` adds the 3px maroon rule on the inline-start edge — used
   * only where the publisher speaks in its own name (the Edition Passport).
   */
  variant?: RecordBlockVariant;
  /** Title row. When present it renders as a real heading. */
  title?: ReactNode;
  /** Explicit heading id; a generated one is used when omitted. */
  titleId?: string;
  /** Heading level keeps the document outline navigable. */
  headingLevel?: 2 | 3 | 4;
  /** Optional trailing slot in the title row (a badge, a count, an action). */
  action?: ReactNode;
  /** Optional footer row (successor link, archive line). */
  footer?: ReactNode;
  children: ReactNode;
  className?: string;
}

/**
 * The structural signature of Direction 1: a bordered statement of fact.
 * Flat by design — a 1px frame border and a paper ground, never elevation.
 */
export function RecordBlock({
  as = "section",
  variant = "plain",
  title,
  titleId,
  headingLevel = 2,
  action,
  footer,
  children,
  className,
}: RecordBlockProps) {
  const generatedId = useId();
  const headingId = titleId ?? `record-${generatedId}`;
  const Tag = as;
  const Heading = `h${headingLevel}` as "h2" | "h3" | "h4";

  return (
    <Tag
      aria-labelledby={title ? headingId : undefined}
      className={cx(
        "border border-frame bg-paper",
        variant === "authoritative" && "border-s-[3px] border-s-brand-500",
        variant === "tinted" && "bg-paper-tint",
        className,
      )}
    >
      <div className={variant === "flush" ? "" : "p-4"}>
        {(title || action) && (
          <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
            {title ? (
              <Heading
                id={headingId}
                className={cx(
                  "font-naskh font-bold",
                  headingLevel === 2 ? "text-h2" : "text-h3",
                  variant === "authoritative"
                    ? "text-brand-900"
                    : "text-ink",
                )}
              >
                {title}
              </Heading>
            ) : (
              <span />
            )}
            {action}
          </div>
        )}
        {children}
        {footer && <div className="mt-3">{footer}</div>}
      </div>
    </Tag>
  );
}
