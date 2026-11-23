import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import type { SiteAssetPayload } from "../app/lib/listing-types";
import { AboutPageView, meta as aboutMeta } from "../app/routes/about";
import { PublicFooter, PublicHeader } from "../app/routes/public-layout";

/**
 * Story 1.17 — the About page is the company's own trust surface.
 *
 * The copy is ground-truthed from the legacy `daralafak.com/about` page
 * (Lesson E), complete in the initial HTML with no JavaScript, and the public
 * chrome gives it a one-tap entrance from the nav and a footer link.
 */

const photo: SiteAssetPayload = {
  key: "about-books",
  url: "/media/brand/about-books.0123456789abcdef.webp",
  ogUrl: "/media/brand/about-books.0123456789abcdef.jpg",
  width: 1024,
  height: 683,
  verified: true,
};

const page = () =>
  renderToStaticMarkup(<AboutPageView photo={photo} />);

describe("about page", () => {
  it("carries the legacy company content without JavaScript", () => {
    const html = page();

    // One h1 leads the page; each legacy section is an h2.
    expect(html.match(/<h1/g)).toHaveLength(1);
    expect(html).toContain("تأسست عام 1990");
    for (const heading of ["رؤيتنا", "رسالتنا", "خدماتنا", "قيمنا"]) {
      expect(html).toMatch(new RegExp(`<h2[^>]*>${heading}</h2>`));
    }

    // The services list preserves the legacy items verbatim.
    expect(html).toContain("نشر وتوزيع الكتاب القانوني");
    expect(html).toContain("توزيع المجلات العلمية");
    expect(html).toContain("عقود النشر والتوزيع الحصري");

    // The values are named, not implied.
    for (const value of ["الجودة", "الشفافية", "الالتزام", "الإبداع"]) {
      expect(html).toContain(value);
    }
    expect(html).toContain("خدمة القارئ والمؤلف أولويتنا");
  });

  it("renders the migrated books photo with intrinsic size and lazy loading", () => {
    const html = page();

    expect(html).toContain(
      'src="/media/brand/about-books.0123456789abcdef.webp"',
    );
    expect(html).toContain('width="1024"');
    expect(html).toContain('height="683"');
    expect(html).toContain('loading="lazy"');
    expect(html).toContain('decoding="async"');
    expect(html).toContain("كتب دار الآفاق المغربية");
  });

  it("stays complete when the brand photo has not been migrated yet", () => {
    const html = renderToStaticMarkup(<AboutPageView photo={null} />);

    expect(html).not.toContain("<img");
    expect(html).toContain("رؤيتنا");
    expect(html).toContain("تأسست عام 1990");
  });

  it("emits a canonical About head with an Arabic title and description", () => {
    const tags = aboutMeta({
      data: { origin: "https://dalfk.example", photo },
    } as never) as Array<Record<string, unknown>>;

    expect(tags).toContainEqual({
      title: "عن الدار — دار الآفاق المغربية",
    });
    expect(tags).toContainEqual({
      tagName: "link",
      rel: "canonical",
      href: "https://dalfk.example/about",
    });
    const description = tags.find(
      (tag) => tag.name === "description",
    )?.content as string;
    expect(description).toContain("1990");
    expect(description).toContain("الكتب القانونية");

    // The migrated photo's JPEG sibling is the share image — WhatsApp-safe.
    expect(tags).toContainEqual({
      property: "og:image",
      content:
        "https://dalfk.example/media/brand/about-books.0123456789abcdef.jpg",
    });
  });
});

describe("public chrome links About", () => {
  it("offers «عن الدار» in the main nav, one tap away", () => {
    const html = renderToStaticMarkup(<PublicHeader />);

    expect(html).toMatch(
      /<a[^>]*href="\/about"[^>]*>[^<]*عن الدار[^<]*<\/a>/,
    );
  });

  it("links /about in the footer alongside the catalog surfaces", () => {
    const html = renderToStaticMarkup(<PublicFooter />);

    expect(html).toMatch(
      /<a[^>]*href="\/about"[^>]*>[^<]*عن الدار[^<]*<\/a>/,
    );
    for (const href of ["/catalog", "/categories", "/authors"]) {
      expect(html).toContain(`href="${href}"`);
    }
  });
});
