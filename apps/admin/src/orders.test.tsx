import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { LedgerView, OrderQuickAddRow } from "./components/order-ledger";
import type { LedgerOrder, LedgerPayload } from "./lib/admin-types";

/**
 * Story 5.1 — the Order Ledger's quick-add row and list.
 *
 * The row is the first focusable element, every field carries a visible Arabic
 * label, free text is accepted, and the empty state keeps the row ready. The
 * list shows each source with its clock time and phone.
 */

const order: LedgerOrder = {
  id: 7,
  title: "قانون الشغل",
  name: null,
  phone: "0612345678",
  city: "الدار البيضاء",
  note: "يتصل بعد الخامسة",
  source: "phone",
  state: "new",
  totalCentimes: 14000,
  lineItems: [
    {
      title: "قانون الشغل",
      bookId: null,
      quantity: 2,
      unitPriceCentimes: 7000,
      lineTotalCentimes: 14000,
    },
  ],
  createdAt: "2026-11-23T09:15:00+00:00",
  updatedAt: "2026-11-23T09:15:00+00:00",
};

const payload: LedgerPayload = { items: [order], empty: false };

describe("order quick-add row", () => {
  it("renders every visible Arabic label and the large add action", () => {
    const html = renderToStaticMarkup(<OrderQuickAddRow />);

    for (const label of [
      "عنوان الكتاب",
      "الكمية",
      "السعر",
      "الهاتف",
      "المدينة",
      "ملاحظة",
      "أضف",
      "هاتف",
      "واتساب",
    ]) {
      expect(html).toContain(label);
    }
  });

  it("is the first thing on the ledger, before any order row", () => {
    const html = renderToStaticMarkup(
      <LedgerView payload={payload} />,
    );

    expect(html.indexOf("عنوان الكتاب")).toBeLessThan(html.indexOf("0612345678"));
    expect(html).toContain("قانون الشغل");
    expect(html).toContain("هاتف");
  });

  it("shows the duplicate prompt instead of silently creating a second order", () => {
    const html = renderToStaticMarkup(
      <OrderQuickAddRow duplicatePhone="0612345678" />,
    );

    expect(html).toContain("هل هذا الطلب موجود؟");
    expect(html).toContain("نعم، أضف طلبًا آخر");
    expect(html).toContain("إلغاء");
  });

  it("keeps the row ready in the honest empty state", () => {
    const html = renderToStaticMarkup(
      <LedgerView payload={{ items: [], empty: true }} />,
    );

    expect(html).toContain("لا توجد طلبات اليوم");
    expect(html).toContain("عنوان الكتاب");
    expect(html).toContain("أضف");
  });

  it("labels the source in the shop's words, never the machine value", () => {
    const html = renderToStaticMarkup(<LedgerView payload={payload} />);

    expect(html).toContain("هاتف");
    expect(html).not.toContain(">phone<");
  });
});
