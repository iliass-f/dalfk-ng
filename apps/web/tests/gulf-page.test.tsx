import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { GulfPageView } from "../app/components/gulf-page-view";
import { meta } from "../app/routes/page";

/**
 * Story 5.8 — the Gulf welcome mat (FR-25).
 *
 * A static, fast page that finally tells GCC buyers how ordering works here:
 * a WhatsApp or email conversation, a per-order shipping quote, bank transfer
 * after confirmation — DR-4 request framing, never an online payment promise.
 * Its OG card must unfurl cleanly in chat.
 */

const page = () =>
  renderToStaticMarkup(<GulfPageView contactEmail="contact@daralafak.com" />);

describe("Gulf welcome mat", () => {
  it("explains the GCC order path end to end", () => {
    const html = page();

    expect(html).toContain("الطلب من دول الخليج");
    expect(html).toContain("عرض سعر");
    expect(html).toContain("الشحن");
    expect(html).toContain("تحويل بنكي");
    expect(html).toContain("لهذا الطلب");
  });

  it("offers a real WhatsApp link and a real email link", () => {
    const html = page();

    expect(html).toContain("https://wa.me/212522833399");
    expect(html).toContain('data-contact-channel="whatsapp"');
    expect(html).toContain("mailto:contact@daralafak.com");
    expect(html).toContain('data-contact-channel="email"');
    expect(html).toContain("راسلنا على واتساب");
    expect(html).toContain("راسلنا بالبريد");
  });

  it("keeps the DR-4 request framing and never promises payment on the site", () => {
    const html = page();

    expect(html).toContain("لا دفع على الموقع");
    expect(html).toContain("نؤكد");
    expect(html).not.toContain("ادفع الآن");
    expect(html).not.toContain("بطاقة");
  });

  it("points back into the catalog", () => {
    const html = page();

    expect(html).toContain('href="/catalog"');
    expect(html).toContain("تصفّح الإصدارات");
  });

  it("renders an OG card that unfurls cleanly in chat", () => {
    const tags = meta({
      data: {
        origin: "https://daralafak.com",
        contactEmail: "contact@daralafak.com",
        photo: {
          key: "about-books",
          url: "/media/brand/about-books.0123456789abcdef.webp",
          ogUrl: "/media/brand/about-books.0123456789abcdef.jpg",
          width: 1024,
          height: 683,
          verified: true,
        },
      },
    } as unknown as Parameters<typeof meta>[0]);
    const serialized = JSON.stringify(tags);

    expect(serialized).toContain("og:title");
    expect(serialized).toContain("og:description");
    expect(serialized).toContain(
      "https://daralafak.com/media/brand/about-books.0123456789abcdef.jpg",
    );
    expect(serialized).toContain("https://daralafak.com/pages/gulf");
    expect(serialized).toContain("twitter:card");
  });
});
