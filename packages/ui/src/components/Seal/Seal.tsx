import { cx } from "../../lib/cx";

import { SEAL_DETAIL_PATH, SEAL_FIELD_PATH } from "./seal-paths";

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
 * The real Dar Al Afak oval seal — the owner's own artwork, traced into two
 * paths (the crimson field with the calligraphy knocked out; the calligraphy
 * and rings themselves) and reused at every size. It becomes the visual
 * vocabulary for edition currency (the Passport badge, the favicon, the OG
 * card) — never a raster re-upload per size.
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
      {/* The source layer is 735×911 decipoints; the mark is centred in the
          square box and scaled by height, y-up. */}
      <g transform="translate(4.635 0) scale(0.005269 -0.005269) translate(0 -9110)">
        {/* The field, with the calligraphy and rings knocked out. */}
        <path d={SEAL_FIELD_PATH} fill="currentColor" />
        {/* The rings and the calligraphy — paper against the field. */}
        <path d={SEAL_DETAIL_PATH} className="fill-paper" />
      </g>
    </svg>
  );
}
