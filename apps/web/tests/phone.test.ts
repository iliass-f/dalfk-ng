import { describe, expect, it } from "vitest";

import {
  checkoutPhoneHint,
  formatCheckoutPhone,
  normalizeCheckoutPhone,
  validateCheckoutPhone,
} from "../app/lib/phone";

/**
 * Story 5.5 — the checkout phone rules, shared by the form and mirrored by the
 * server (`services/orders.normalize_public_phone`). A wrong number means a
 * lost order, so this is the one field validated live.
 */
describe("checkout phone", () => {
  it.each([
    ["0612345678", "212612345678", "06 12 34 56 78"],
    ["+212 612 345 678", "212612345678", "06 12 34 56 78"],
    ["00212612345678", "212612345678", "06 12 34 56 78"],
    ["0712345678", "212712345678", "07 12 34 56 78"],
    ["0522123456", "212522123456", "05 22 12 34 56"],
    ["+966 50 123 4567", "966501234567", "+966 50 123 4567"],
    ["00966501234567", "966501234567", "+966 50 123 4567"],
    ["+971 50 123 4567", "971501234567", "+971 50 123 4567"],
    ["+974 3312 3456", "97433123456", "+974 3312 3456"],
    ["+965 5012 3456", "96550123456", "+965 5012 3456"],
    ["+973 3612 3456", "97336123456", "+973 3612 3456"],
    ["+968 9123 4567", "96891234567", "+968 9123 4567"],
  ])("accepts %s", (input, normalized, display) => {
    expect(validateCheckoutPhone(input)).toBeNull();
    expect(normalizeCheckoutPhone(input)).toBe(normalized);
    expect(formatCheckoutPhone(input)).toBe(display);
  });

  it.each([
    "123456",
    "0612345",
    "+33 6 12 34 56 78",
    "061234567890123",
    "+212 412 345 678",
    "+974 12345678",
    "+965 12345678",
    "+973 12345678",
    "+968 12345678",
    "+966 123456789",
    "",
  ])("refuses %s with a specific Arabic sentence", (input) => {
    const message = validateCheckoutPhone(input);

    expect(message).toBeTruthy();
    expect(message).toContain("مغربي");
    expect(message).toContain("خليجي");
  });

  it("offers the live format hint and a progressive echo while typing", () => {
    expect(checkoutPhoneHint("")).toBe("06X XX XX XX");
    expect(checkoutPhoneHint("0612")).toBe("06 12");
    expect(checkoutPhoneHint("0612345678")).toBe("06 12 34 56 78");
    expect(checkoutPhoneHint("+9665")).toBe("+966 5");
    expect(checkoutPhoneHint("abc")).toBe("06X XX XX XX");
  });
});
