/**
 * Deterministic Arabic date formatting.
 *
 * `Intl` month names differ slightly between Node's ICU and each browser's,
 * which would make a prerendered page hydrate with a different string. A tiny
 * explicit table keeps build output and hydration byte-identical, while still
 * reading naturally in Arabic.
 */

const ARABIC_MONTHS = [
  "يناير",
  "فبراير",
  "مارس",
  "أبريل",
  "مايو",
  "يونيو",
  "يوليو",
  "أغسطس",
  "سبتمبر",
  "أكتوبر",
  "نوفمبر",
  "ديسمبر",
] as const;

export function formatArabicDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) {
    return "";
  }
  return `${date.getUTCDate()} ${ARABIC_MONTHS[date.getUTCMonth()]} ${date.getUTCFullYear()}`;
}
