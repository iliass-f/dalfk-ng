import { cx } from "../../lib/cx";
import { attributionLineStrings } from "./strings";

export type AttributionKind = "published-by" | "distributed-for" | "co-published";

export type AttributionLineProps = { className?: string } & (
  | { kind: "published-by"; publisher?: string }
  | { kind: "distributed-for"; publisher: string }
  | { kind: "co-published"; publisher: string }
);

const roles: Record<AttributionKind, string> = {
  "published-by": attributionLineStrings.publishedBy,
  "distributed-for": attributionLineStrings.distributedFor,
  "co-published": attributionLineStrings.coPublished,
};

/**
 * "Who actually publishes this" is a legal fact, not a text field. The role is
 * quiet; the name carries the weight. Screen readers hear one sentence.
 */
export function AttributionLine(props: AttributionLineProps) {
  const name =
    props.kind === "published-by"
      ? (props.publisher ?? attributionLineStrings.selfPublisher)
      : props.publisher;
  const role = roles[props.kind];

  return (
    <p
      className={cx("font-sans-ar text-meta text-ink", props.className)}
      aria-label={attributionLineStrings.combined(role, name)}
    >
      <span aria-hidden="true" className="text-ink-faint">
        {role}
      </span>{" "}
      <span aria-hidden="true">{name}</span>
    </p>
  );
}
