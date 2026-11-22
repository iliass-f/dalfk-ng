import { cx } from "../../lib/cx";

export interface SealProps {
  /** Rendered edge length in px. 24 = badge, 40 = favicon, 48+ = header. */
  size?: number;
  /** Print/monochrome use: ink on paper instead of the brand crimson. */
  monochrome?: boolean;
  /** When provided, the mark is exposed as an image with this Arabic name. */
  label?: string;
  className?: string;
}

/**
 * The Dar Al Afak oval seal, rendered as one inline SVG and reused at every
 * size. It becomes the visual vocabulary for edition currency (the Passport
 * badge, the favicon, the OG card) — never a raster re-upload per size.
 *
 * The mark is decorative by default (`aria-hidden`); pass `label` only where
 * it carries meaning on its own.
 */
export function Seal({ size = 40, monochrome, label, className }: SealProps) {
  const labelled = typeof label === "string" && label.length > 0;

  return (
    <svg
      viewBox="0 0 48 48"
      width={size}
      height={size}
      role={labelled ? "img" : undefined}
      aria-label={labelled ? label : undefined}
      aria-hidden={labelled ? undefined : "true"}
      focusable="false"
      className={cx(
        "shrink-0",
        monochrome ? "text-ink" : "text-brand-500",
        className,
      )}
    >
      {/* The seal field. */}
      <ellipse cx="24" cy="24" rx="21.5" ry="23" fill="currentColor" />
      {/* The white frame ring — the mark's second sampled colour. */}
      <ellipse
        cx="24"
        cy="24"
        rx="16.75"
        ry="18.25"
        fill="none"
        strokeWidth="1.5"
        className="stroke-paper"
      />
      {/* A calligraphic knot in place of live text, so the mark renders
          identically before any font has loaded. */}
      <path
        d="M24 10.5c2.6 4.1 2.6 9.2 0 13.3-2.6-4.1-2.6-9.2 0-13.3Z"
        className="fill-paper"
      />
      <path
        d="M15.5 26.5c3.2-2.1 6.1-2.9 8.5-2.9s5.3.8 8.5 2.9c-2.7 3.1-5.5 4.6-8.5 4.6s-5.8-1.5-8.5-4.6Z"
        className="fill-paper"
      />
      <circle cx="24" cy="34.75" r="1.4" className="fill-paper" />
    </svg>
  );
}
