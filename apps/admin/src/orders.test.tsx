import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { LedgerView, OrderQuickAddRow } from "./components/order-ledger";
import type { LedgerOrder, LedgerPayload } from "./lib/admin-types";
import { LEDGER_POLL_MS } from "./routes/orders";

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
  state: "contacted",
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
  contactedAt: "2026-11-23T09:20:00+00:00",
  preparedAt: null,
  doneAt: null,
  cancelledAt: null,
  cancelReason: null,
  isStale: false,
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

  it("renders the four state buttons in operational order, 56px, aria-pressed", () => {
    const html = renderToStaticMarkup(<LedgerView payload={payload} />);

    const order = [">جديد<", ">تم التواصل<", ">تم التجهيز<", ">تم<"].map(
      (label) => html.indexOf(label),
    );
    expect(order.every((index) => index >= 0)).toBe(true);
    expect([...order].sort((a, b) => a - b)).toEqual(order);
    expect(html).toContain('aria-pressed="true"');
    expect(html).toContain('aria-pressed="false"');
    expect(html).toContain('role="radiogroup"');
    expect(html).toContain("min-h-14");
    // A normal tap is one tap — no confirmation dialog.
    expect(html).not.toContain("هل أنت متأكد");
  });

  it("flags a stale order in words and announces it", () => {
    const html = renderToStaticMarkup(
      <LedgerView payload={{ items: [{ ...order, isStale: true }], empty: false }} />,
    );

    expect(html).toContain("متأخر");
    expect(html).toContain("لم يُتواصل معه");
    expect(html).toContain('role="status"');
  });

  it("requires a reason before cancelling, in the shop's words", () => {
    const html = renderToStaticMarkup(<LedgerView payload={payload} />);

    expect(html).toContain("إلغاء الطلب");
    expect(html).toContain("سبب الإلغاء");
    expect(html).toContain("تأكيد الإلغاء");
    expect(html).toContain("العميل ألغى");
  });

  it("polls the ledger every 30 seconds without replacing the rows", () => {
    expect(LEDGER_POLL_MS).toBe(30_000);
  });
});


describe("tap-to-act and the returning customer", () => {
  const returning: LedgerOrder = {
    ...order,
    phone: "0612345678",
    customerOrderCount: 3,
    customerHistory: [
      {
        id: 5,
        title: "قانون الجنائي",
        source: "web",
        state: "done",
        totalCentimes: 9500,
        createdAt: "2026-11-10T10:00:00+00:00",
      },
      {
        id: 4,
        title: "الالتزامات والعقود",
        source: "phone",
        state: "cancelled",
        totalCentimes: 7000,
        createdAt: "2026-10-02T12:30:00+00:00",
      },
    ],
  };

  it("renders the phone as a real dial link and a WhatsApp link with labels", () => {
    const html = renderToStaticMarkup(
      <LedgerView payload={{ items: [returning], empty: false }} />,
    );

    expect(html).toContain('href="tel:0612345678"');
    expect(html).toContain('aria-label="اتصل بالعميل على الرقم 0612345678"');
    expect(html).toContain('href="https://wa.me/212612345678"');
    expect(html).toContain(
      'aria-label="راسل العميل على واتساب على الرقم 0612345678"',
    );
    expect(html).toContain("اتصل بالعميل");
    expect(html).toContain("راسل العميل على واتساب");
  });

  it("opens WhatsApp with an international GCC number already saved", () => {
    const gulf: LedgerOrder = { ...order, phone: "966501234567" };
    const html = renderToStaticMarkup(
      <LedgerView payload={{ items: [gulf], empty: false }} />,
    );

    expect(html).toContain('href="https://wa.me/966501234567"');
    expect(html).toContain('href="tel:966501234567"');
  });

  it("shows the number's other orders for a returning customer", () => {
    const html = renderToStaticMarkup(
      <LedgerView payload={{ items: [returning], empty: false }} />,
    );

    expect(html).toContain("عميل عائد — 3 طلبات");
    expect(html).toContain("طلبات أخرى لهذا الرقم");
    expect(html).toContain("قانون الجنائي");
    expect(html).toContain("الالتزامات والعقود");
    expect(html).toContain("95.00 د.م.");
    expect(html).toContain("تم");
    // Recognition by number alone: no account, no sign-up, no profile.
    expect(html).not.toContain("إنشاء حساب");
    expect(html).not.toContain("تسجيل الدخول");
    expect(html).not.toContain("حساب جديد");
  });

  it("never shows history for a first-time customer", () => {
    const html = renderToStaticMarkup(
      <LedgerView payload={{ items: [order], empty: false }} />,
    );

    expect(html).not.toContain("عميل عائد");
    expect(html).not.toContain("طلبات أخرى لهذا الرقم");
  });
});


describe("the packing slip entry point", () => {
  it("gives every card one-tap access to its printable slip", () => {
    const html = renderToStaticMarkup(
      <LedgerView payload={{ items: [order], empty: false }} />,
    );

    expect(html).toContain('href="/admin/orders/7/slip"');
    expect(html).toContain("طباعة وصل الإرسال");
    expect(html).toContain("طباعة وصل الإرسال — قانون الشغل");
  });
});


describe("customer data lifecycle", () => {
  it("offers copy, correction and the one-action deletion on a live card", () => {
    const html = renderToStaticMarkup(
      <LedgerView payload={{ items: [order], empty: false }} />,
    );

    expect(html).toContain("بيانات العميل");
    expect(html).toContain("انسخ بيانات العميل");
    expect(html).toContain("صحّح بيانات العميل");
    expect(html).toContain("احذف بيانات العميل");
    expect(html).toContain("احذف البيانات نهائيًا");
    expect(html).toContain("الاسم والهاتف والمدينة والملاحظة");
    // The access path is the visible, selectable card itself.
    expect(html).toContain('href="tel:0612345678"');
  });

  it("renders an anonymized order with no identity and no contact links", () => {
    const anonymized: LedgerOrder = {
      ...order,
      name: null,
      phone: null,
      city: null,
      note: null,
      anonymizedAt: "2026-11-24T10:00:00+00:00",
      customerOrderCount: 1,
      customerHistory: [],
    };
    const html = renderToStaticMarkup(
      <LedgerView payload={{ items: [anonymized], empty: false }} />,
    );

    expect(html).toContain("بيانات العميل محذوفة");
    expect(html).toContain("لا رقم هاتف");
    expect(html).not.toContain("tel:");
    expect(html).not.toContain("wa.me");
    expect(html).not.toContain("انسخ بيانات العميل");
    expect(html).not.toContain("احذف بيانات العميل");
    expect(html).not.toContain("0612345678");
  });
});


describe("R2 keyboard and announcement contract", () => {
  const stale: LedgerOrder = { ...order, isStale: true };

  it("uses native, orderable controls with no positive tabindex", () => {
    const html = renderToStaticMarkup(
      <LedgerView payload={{ items: [stale], empty: false }} />,
    );

    // No tabindex traps or positive ordering anywhere in the ledger.
    expect(html).not.toMatch(/tabindex="[1-9]/);
    // The state row is a radiogroup whose members announce their pressed state.
    expect(html).toContain('role="radiogroup"');
    expect(html).toContain('aria-pressed="true"');
    // Cancellation and the customer tools are native disclosures.
    expect(html).toContain("<details");
    expect(html).toContain("<summary");
    // Every action is a real button/link, never a div-with-click.
    expect(html).not.toContain('role="button"');
  });

  it("announces the stale flag and the state timestamps in words", () => {
    const html = renderToStaticMarkup(
      <LedgerView payload={{ items: [stale], empty: false }} />,
    );

    expect(html).toContain('role="status"');
    expect(html).toContain("متأخر");
    expect(html).toContain("طلب متأخر");
  });
});
