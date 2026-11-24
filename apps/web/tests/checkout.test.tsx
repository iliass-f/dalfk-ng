import { formatPrice } from "@dalfk/ui";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import type { CartItem } from "../app/components/cart/cart-store";
import {
  CheckoutConfirmation,
  CheckoutEmpty,
  CheckoutFormView,
  CheckoutShell,
  whatsappOrderHref,
} from "../app/components/checkout/checkout-view";

/**
 * Story 5.5 — the one-screen checkout's surfaces.
 *
 * The cart summary and computed total sit above the four fields; the phone is
 * watched live; the submit is never a disabled button; and the confirmation is
 * one atomic DR-4 promise. The empty tray is a page with a browse CTA, never a
 * disabled checkout.
 */

const line = (overrides: Partial<CartItem> = {}): CartItem => ({
  slug: "code-civil-marocain-2024",
  title: "القانون المدني المغربي",
  coverUrl: null,
  unitPriceCentimes: 7000,
  quantity: 2,
  ...overrides,
});

const values = {
  name: "الحاج العربي",
  phone: "0612345678",
  city: "الدار البيضاء",
  note: "",
};

const noop = () => {};

function form(overrides: Record<string, unknown> = {}) {
  return renderToStaticMarkup(
    <CheckoutFormView
      items={[line()]}
      values={values}
      errors={{}}
      busy={false}
      formError={null}
      onChange={noop}
      onBlur={noop}
      onSubmit={noop}
      whatsappHref={whatsappOrderHref([line()])}
      {...overrides}
    />,
  );
}

describe("checkout form", () => {
  it("puts the cart summary and computed total above the four fields", () => {
    const html = form();

    const summary = html.indexOf("ملخّص الطلب");
    const name = html.indexOf("الاسم الكامل");
    const phone = html.indexOf("رقم الهاتف");
    const city = html.indexOf("المدينة");
    const note = html.indexOf("ملاحظة");

    expect(summary).toBeGreaterThan(-1);
    expect(summary).toBeLessThan(name);
    expect(name).toBeLessThan(phone);
    expect(phone).toBeLessThan(city);
    expect(city).toBeLessThan(note);
    expect(html).toContain("القانون المدني المغربي");
    expect(html).toContain(formatPrice(14000));
  });

  it("carries visible labels, the live phone hint and no disabled submit", () => {
    const html = form();

    expect(html).toContain("06X XX XX XX");
    expect(html).toContain("إرسال الطلب");
    expect(html).not.toContain("disabled");
    expect(html).toContain('type="tel"');
    expect(html).toContain('autoComplete="tel"');
  });

  it("shows the busy state without disabling the button", () => {
    const html = form({ busy: true });

    expect(html).toContain("جارٍ الإرسال…");
    expect(html).not.toContain("disabled");
    expect(html).toContain('aria-busy="true"');
  });

  it("renders a server field error beneath its field and keeps the value", () => {
    const html = form({
      errors: { phone: "أدخل رقمًا مغربيًا أو خليجيًا صحيحًا." },
    });

    expect(html).toContain("أدخل رقمًا مغربيًا أو خليجيًا صحيحًا.");
    expect(html).toContain('value="0612345678"');
  });

  it("renders a form-level rate-limit message as an alert", () => {
    const html = form({
      formError: "تلقّينا طلبات كثيرة من هذا الجهاز. انتظر دقيقة ثم أعد المحاولة.",
    });

    expect(html).toContain('role="alert"');
    expect(html).toContain("انتظر دقيقة");
  });

  it("keeps the honeypot out of the way of people and assistive tech", () => {
    const html = form();

    expect(html).toContain('name="website"');
    expect(html).toContain('tabindex="-1"');
    expect(html).toContain('aria-hidden="true"');
    expect(html).toContain("hidden");
  });

  it("offers a WhatsApp message carrying every line and the computed total", () => {
    const href = whatsappOrderHref([
      line(),
      line({ slug: "penal", title: "القانون الجنائي", quantity: 1, unitPriceCentimes: 9500 }),
    ]);

    expect(href.startsWith("https://wa.me/212522833399?text=")).toBe(true);
    const message = decodeURIComponent(href.split("?text=")[1]);
    expect(message).toContain("القانون المدني المغربي × ٢");
    expect(message).toContain("القانون الجنائي × ١");
    expect(message).toContain(`المجموع: ${formatPrice(23500)}`);
    expect(form()).toContain("أرسل الطلب على واتساب");
  });
});

describe("checkout states", () => {
  it("is honest when the tray is empty — browse, never a disabled submit", () => {
    const html = renderToStaticMarkup(<CheckoutEmpty />);

    expect(html).toContain("سلّتك فارغة");
    expect(html).toContain('href="/catalog"');
    expect(html).toContain("تصفّح الإصدارات");
    expect(html).not.toContain("إرسال الطلب");
    expect(html).not.toContain("disabled");
  });

  it("renders a neutral shell before the persisted tray is read", () => {
    const html = renderToStaticMarkup(<CheckoutShell />);

    expect(html).toContain("إتمام الطلب");
    expect(html).toContain("جارٍ تجهيز سلّتك…");
    expect(html).not.toContain("سلّتك فارغة");
  });

  it("announces the confirmation as one complete atomic promise", () => {
    const message =
      "طلبك أُرسل. سنتصل بك اليوم على الرقم 06 12 34 56 78.";
    const html = renderToStaticMarkup(
      <CheckoutConfirmation message={message} />,
    );

    expect(html).toContain('role="status"');
    expect(html).toContain('aria-live="polite"');
    expect(html).toContain('aria-atomic="true"');
    expect(html).toContain(message);
    expect(html).not.toContain("الدفع");
    expect(html).toContain('href="/catalog"');
  });
});
