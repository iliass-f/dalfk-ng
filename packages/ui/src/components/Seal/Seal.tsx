import { cx } from "../../lib/cx";

import { SEAL_DETAIL_PATH, SEAL_FIELD_PATH } from "./seal-paths";

/** The `<symbol>` id every `<SealDef>`-carrying document defines once. */
const SEAL_SYMBOL_ID = "dalfk-seal";

export interface SealDefsProps {
  className?: string;
}

/**
 * Define the seal once per document. `Seal` instances become ~150-byte
 * `<use>` references instead of embedding the full traced geometry every
 * time — the seal renders per book card (edition currency), so without the
 * sprite the catalog page carried the mark ~25 times (~195 kB raw HTML).
 *
 * Render this once per root (the web `root.tsx` shell, the admin shell and
 * its sign-in/recover routes). The symbol keeps the artwork's native
 * 735×911 viewBox; each `<use>` scales it into its own square box.
 */
export function SealDefs({ className }: SealDefsProps) {
  return (
    <svg
      aria-hidden="true"
      focusable="false"
      style={{ position: "absolute", width: 0, height: 0, overflow: "hidden" }}
      className={className}
    >
      <symbol id={SEAL_SYMBOL_ID} viewBox="0 0 735 911">
        {/* The field takes the instance's colour; the rings and calligraphy
            are paper against it — the same two-colour system as before. */}
        <path d={SEAL_FIELD_PATH} fill="currentColor" />
        <path d={SEAL_DETAIL_PATH} fill="var(--color-paper)" />
      </symbol>
    </svg>
  );
}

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
 * The real Dar Al Afak oval seal — the owner's own artwork, traced once into
 * `seal-paths.ts` and stamped at every size through the document's sprite
 * (`SealDefs`). It becomes the visual vocabulary for edition currency (the
 * Passport badge, the favicon, the OG card) — never a raster re-upload per
 * size.
 *
 * The mark is decorative by default (`aria-hidden`); pass `label` only where
 * it carries meaning on its own. Monochrome switches the instance's
 * `currentColor`; the paper details resolve through `--color-paper`.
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
      <use href={`#${SEAL_SYMBOL_ID}`} />
    </svg>
  );
}
