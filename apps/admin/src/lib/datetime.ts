/**
 * The admin's date/time display.
 *
 * One formatter so the ledger, the order card and the printed packing slip
 * show the same instant the same way (Africa/Casablanca is the browser's
 * concern; the server sends ISO timestamps).
 */
export function formatWhen(value: string | null): string {
  if (!value) {
    return "—";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "—";
  }
  return new Intl.DateTimeFormat("ar-MA", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}
