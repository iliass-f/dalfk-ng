/**
 * The checkout phone rules (Story 5.5), mirrored by
 * `server/app/services/orders.normalize_public_phone`.
 *
 * A reachable number is the order: Moroccan local/international forms and GCC
 * numbers with their country code are accepted; anything else is refused with
 * one specific Arabic sentence. The form echoes the grouped number while the
 * visitor types so the expected shape is visible without a placeholder-only
 * label.
 */

/** How each GCC country groups its national number after the code. */
const GCC_GROUPS: Record<string, number[]> = {
  "966": [2, 3, 4],
  "971": [2, 3, 4],
  "974": [4, 4],
  "965": [4, 4],
  "973": [4, 4],
  "968": [4, 4],
};

const GCC_BODIES: Record<string, RegExp> = {
  "966": /^5\d{8}$/,
  "971": /^5\d{8}$/,
  "974": /^[3567]\d{7}$/,
  "965": /^[569]\d{7}$/,
  "973": /^[367]\d{7}$/,
  "968": /^[79]\d{7}$/,
};

export const PHONE_FORMAT_MESSAGE =
  "أدخل رقمًا مغربيًا (06XXXXXXXX) أو خليجيًا مع رمز الدولة (مثل ‎+966 50 123 4567).";

export const PHONE_HINT = "06X XX XX XX";

function group(value: string, sizes: number[]): string {
  const parts: string[] = [];
  let index = 0;
  for (const size of sizes) {
    if (index >= value.length) {
      break;
    }
    parts.push(value.slice(index, index + size));
    index += size;
  }
  if (index < value.length) {
    parts.push(value.slice(index));
  }
  return parts.join(" ");
}

function digitsOf(value: string): string {
  return (value ?? "").replace(/\D/g, "");
}

/** Canonical digit form (Morocco → `212…`), or `null` when not reachable. */
export function normalizeCheckoutPhone(value: string): string | null {
  let digits = digitsOf(value);
  if (digits.startsWith("00")) {
    digits = digits.slice(2);
  }

  const local = /^0([5-7]\d{8})$/.exec(digits);
  if (local) {
    return `212${local[1]}`;
  }
  const international = /^212([5-7]\d{8})$/.exec(digits);
  if (international) {
    return `212${international[1]}`;
  }

  for (const [code, body] of Object.entries(GCC_BODIES)) {
    if (digits.startsWith(code) && body.test(digits.slice(code.length))) {
      return digits;
    }
  }
  return null;
}

export function validateCheckoutPhone(value: string): string | null {
  return normalizeCheckoutPhone(value) ? null : PHONE_FORMAT_MESSAGE;
}

/** `212612345678` → `06 12 34 56 78`; GCC → `+966 50 123 4567`. */
export function formatCheckoutPhone(value: string): string {
  const normalized = normalizeCheckoutPhone(value);
  if (!normalized) {
    return (value ?? "").trim();
  }
  if (normalized.startsWith("212")) {
    return group(`0${normalized.slice(3)}`, [2, 2, 2, 2, 2]);
  }
  for (const [code, sizes] of Object.entries(GCC_GROUPS)) {
    if (normalized.startsWith(code)) {
      return `+${code} ${group(normalized.slice(code.length), sizes)}`;
    }
  }
  return normalized;
}

/**
 * The live hint under the field: the expected shape while empty, then a
 * progressive grouping of what has been typed (international numbers keep
 * their `+code`).
 */
export function checkoutPhoneHint(value: string): string {
  const raw = (value ?? "").trim();
  const digits = digitsOf(raw);
  if (!digits) {
    return PHONE_HINT;
  }

  const international = raw.startsWith("+") || raw.startsWith("00");
  let body = digits;
  if (body.startsWith("00")) {
    body = body.slice(2);
  }

  if (international) {
    for (const [code, sizes] of Object.entries(GCC_GROUPS)) {
      if (body.startsWith(code)) {
        return `+${code} ${group(body.slice(code.length), sizes)}`;
      }
    }
    return `+${group(body, [3, 3, 3, 3])}`;
  }

  if (body.startsWith("212")) {
    return group(`0${body.slice(3)}`, [2, 2, 2, 2, 2]);
  }
  return group(body, [2, 2, 2, 2, 2]);
}
