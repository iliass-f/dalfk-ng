import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import { FONT_PRELOADS } from "../app/fonts";
import { links } from "../app/root";
import { DocumentShell } from "../app/shell";
import { rootStrings } from "../app/strings";

const html = renderToStaticMarkup(
  <DocumentShell
    head={<title>دار الآفاق المغربية</title>}
  >
    <main id="main">
      <p>محتوى</p>
    </main>
  </DocumentShell>,
);

describe("RTL root layout", () => {
  it("declares Arabic and RTL on the document element", () => {
    expect(html).toContain('<html lang="ar" dir="rtl">');
  });

  it("makes the skip link the first focusable element", () => {
    const firstLink = html.indexOf("<a ");
    const firstButton = html.indexOf("<button");
    const firstInput = html.indexOf("<input");
    const focusables = [firstLink, firstButton, firstInput].filter(
      (index) => index >= 0,
    );
    const first = Math.min(...focusables);

    expect(first).toBe(firstLink);
    expect(html.slice(firstLink, firstLink + 240)).toContain('href="#main"');
    expect(html).toContain(rootStrings.skipToContent);
  });

  it("preloads exactly the decided above-fold set", () => {
    const links_ = (
      links as unknown as () => Array<Record<string, unknown>>
    )();
    const preloads = links_.filter((link) => link.rel === "preload");
    expect(preloads.map((link) => link.href)).toEqual([
      "/fonts/noto-naskh-arabic-700.woff2",
      "/fonts/noto-sans-arabic-600.woff2",
    ]);
    for (const preload of preloads) {
      expect(preload.as).toBe("font");
      expect(preload.type).toBe("font/woff2");
      expect(preload.crossOrigin).toBe("anonymous");
    }
    expect(FONT_PRELOADS).toHaveLength(2);
  });

  it("renders the seal favicon", () => {
    const links_ = (
      links as unknown as () => Array<Record<string, unknown>>
    )();
    expect(links_).toContainEqual({
      rel: "icon",
      href: "/favicon.svg",
      type: "image/svg+xml",
    });
  });
});
