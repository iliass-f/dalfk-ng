import { describe, expect, it } from "vitest";

import { telHref, whatsappHref, whatsappNumber } from "./lib/phone";

/**
 * Story 5.6 — tap-to-act intents must actually open the dialer/WhatsApp.
 * The ledger stores normalized digits, but staff-entered phones may still be
 * local `0…` numbers; WhatsApp needs the international form.
 */
describe("tap-to-act phone links", () => {
  it("turns a local number into an international WhatsApp number", () => {
    expect(whatsappNumber("0612345678")).toBe("212612345678");
    expect(whatsappNumber("+212 612 345 678")).toBe("212612345678");
    expect(whatsappNumber("00212612345678")).toBe("212612345678");
    expect(whatsappNumber("966501234567")).toBe("966501234567");
    expect(whatsappNumber("")).toBe("");
  });

  it("builds a real tel: link and a wa.me link with no plus sign", () => {
    expect(telHref("0612345678")).toBe("tel:0612345678");
    expect(telHref("+212 612 345 678")).toBe("tel:+212612345678");
    expect(whatsappHref("0612345678")).toBe("https://wa.me/212612345678");
    expect(whatsappHref("+966 50 123 4567")).toBe(
      "https://wa.me/966501234567",
    );
  });
});
