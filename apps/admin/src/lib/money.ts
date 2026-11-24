/**
 * The admin's money display (Story 5.1 onward).
 *
 * One helper so the ledger and the printed packing slip can never disagree:
 * integer centimes in, the shop's dirham text out. The public site uses the
 * legacy comma format; the admin keeps the dot so staff-entered decimals and
 * the tally read alike on screen and on paper.
 */
export function money(centimes: number): string {
  return `${(centimes / 100).toFixed(2)} د.م.`;
}
