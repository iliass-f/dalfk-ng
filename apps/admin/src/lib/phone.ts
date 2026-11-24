/**
 * Tap-to-act helpers (Story 5.6, FR-22).
 *
 * The ledger stores normalized digits, but a staff-entered phone may still be
 * the local `0…` form. WhatsApp needs the international number without a plus,
 * while the dialer wants a real `tel:` link that works on any device.
 */

/** `0612345678` → `212612345678`; international digits pass through. */
export function whatsappNumber(phone: string): string {
  const digits = (phone ?? "").replace(/\D/g, "");
  if (!digits) {
    return "";
  }
  if (digits.startsWith("00")) {
    return digits.slice(2);
  }
  if (digits.startsWith("0")) {
    return `212${digits.slice(1)}`;
  }
  return digits;
}

export function telHref(phone: string): string {
  const digits = (phone ?? "").replace(/[^\d+]/g, "");
  return digits ? `tel:${digits}` : "";
}

export function whatsappHref(phone: string): string {
  const number = whatsappNumber(phone);
  return number ? `https://wa.me/${number}` : "";
}
