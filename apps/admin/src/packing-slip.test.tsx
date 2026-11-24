import { readFileSync } from "node:fs";

import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import type { LedgerOrder } from "./lib/admin-types";
import { PackingSlip } from "./components/packing-slip";

/**
 * Story 5.7 — the packing slip (FR-24).
 *
 * A preparer prints one sheet: the line items with quantities, the customer's
 * city and note, the computed total as guidance, and the shop's contact
 * details. Admin chrome is dropped by the print stylesheet; the screen keeps a
 * clear print action and a way back.
 */

const order: LedgerOrder = {
  id: 42,
  title: "قانون الشغل",
  name: "الحاج العربي",
  phone: "0612345678",
  city: "الدار البيضاء",
  note: "يتصل بعد الخامسة",
  source: "web",
  state: "prepared",
  totalCentimes: 42500,
  lineItems: [
    {
      title: "قانون الشغل",
      bookId: 1,
      quantity: 2,
      unitPriceCentimes: 7000,
      lineTotalCentimes: 14000,
    },
    {
      title: "قانون الجنائي",
      bookId: 2,
      quantity: 3,
      unitPriceCentimes: 9500,
      lineTotalCentimes: 28500,
    },
  ],
  createdAt: "2026-11-23T09:15:00+00:00",
  updatedAt: "2026-11-23T09:30:00+00:00",
  contactedAt: "2026-11-23T09:20:00+00:00",
  preparedAt: "2026-11-23T09:30:00+00:00",
  doneAt: null,
  cancelledAt: null,
  cancelReason: null,
  isStale: false,
};

const render = (overrides: Partial<LedgerOrder> = {}) =>
  renderToStaticMarkup(<PackingSlip order={{ ...order, ...overrides }} />);

describe("packing slip", () => {
  it("prints the mixed-quantity lines with their own totals", () => {
    const html = render();

    expect(html).toContain("قانون الشغل");
    expect(html).toContain("قانون الجنائي");
    expect(html).toContain(">2<");
    expect(html).toContain(">3<");
    // 2 × 70,00 and 3 × 95,00 (admin money format), then the computed total.
    expect(html).toContain("70.00 د.م.");
    expect(html).toContain("140.00 د.م.");
    expect(html).toContain("95.00 د.م.");
    expect(html).toContain("285.00 د.م.");
    expect(html).toContain("425.00 د.م.");
  });

  it("carries the customer's city, note and contact details", () => {
    const html = render();

    expect(html).toContain("الحاج العربي");
    expect(html).toContain("الدار البيضاء");
    expect(html).toContain("يتصل بعد الخامسة");
    expect(html).toContain("0612345678");
  });

  it("identifies the order and its state on the sheet", () => {
    const html = render();

    expect(html).toContain("وصل إرسال");
    expect(html).toContain("42");
    expect(html).toContain("تم التجهيز");
    expect(html).toContain("2026");
  });

  it("carries the shop's own contact details", () => {
    const html = render();

    expect(html).toContain("دار الآفاق المغربية");
    expect(html).toContain('href="tel:+212522833399"');
    expect(html).toContain("05 22 83 33 99");
    expect(html).toContain("wa.me/212522833399");
  });

  it("frames the total as preparer guidance, never as payment", () => {
    const html = render();

    expect(html).toContain("للتوجيه");
    expect(html).toContain("لا يُدفع على الموقع");
    expect(html).not.toContain("بطاقة");
    expect(html).not.toContain("ادفع الآن");
  });

  it("prints for an order in any state", () => {
    const html = render({
      state: "cancelled",
      cancelReason: "العميل ألغى",
    });

    expect(html).toContain("ملغى");
    expect(html).toContain("قانون الشغل");
    expect(html).toContain("425.00 د.م.");
  });

  it("hides its screen controls and the admin chrome when printed", () => {
    const html = render();
    const shellSource = readFileSync(
      new URL("./shell.tsx", import.meta.url),
      "utf-8",
    );

    expect(html).toContain("print:hidden");
    expect(html).toContain("اطبع الوصل");
    // The sheet itself uses print-safe borders.
    expect(html).toContain("print:border-ink");
    // Page chrome (skip link, header/nav) is dropped by the print stylesheet.
    expect(shellSource).toContain("print:hidden");
    expect(shellSource).toContain("print:p-0");
  });
});


describe("packing slip for a deleted customer", () => {
  it("prints without inventing contact details", () => {
    const html = renderToStaticMarkup(
      <PackingSlip
        order={{
          ...order,
          name: null,
          phone: null,
          city: null,
          note: null,
          anonymizedAt: "2026-11-24T10:00:00+00:00",
        }}
      />,
    );

    expect(html).toContain("بيانات العميل محذوفة");
    expect(html).toContain("425.00 د.م.");
    expect(html).not.toContain("tel:0612345678");
    expect(html).not.toContain("wa.me/212612345678");
  });
});
