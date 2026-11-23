import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";

import {
  AttributionLine,
  BookCard,
  EditionPassport,
  PriceTag,
  RecordBlock,
  Seal,
  StockChip,
  ThumbBar,
  formatPrice,
} from "../index";

const render = (element: Parameters<typeof renderToStaticMarkup>[0]) =>
  renderToStaticMarkup(element);

describe("RecordBlock", () => {
  it("renders a semantic section with a real heading", () => {
    const html = render(
      <RecordBlock variant="authoritative" title="سجل" headingLevel={2}>
        <p>محتوى</p>
      </RecordBlock>,
    );
    expect(html).toContain('<section aria-labelledby="');
    expect(html).toContain("<h2");
    expect(html).toContain("سجل");
    expect(html).toContain("border-s-[3px]");
    expect(html).toContain("border-s-brand-500");
  });

  it("supports the plain, tinted and flush variants", () => {
    const plain = render(<RecordBlock>محتوى</RecordBlock>);
    const tinted = render(<RecordBlock variant="tinted">محتوى</RecordBlock>);
    const flush = render(<RecordBlock variant="flush">محتوى</RecordBlock>);
    expect(plain).not.toContain("bg-paper-tint");
    expect(tinted).toContain("bg-paper-tint");
    expect(flush).toContain("border-frame");
    expect(flush).not.toContain("p-4");
  });
});

describe("StockChip", () => {
  it("never renders colour alone: available carries its label and icon", () => {
    const html = render(<StockChip state="available" />);
    expect(html).toContain("متوفر");
    expect(html).toContain("متوفر — يمكن طلبه الآن");
    expect(html).toContain("<svg");
    expect(html).toContain('aria-hidden="true"');
    expect(html).toContain("bg-stock-available");
  });

  it("pairs on-order with its notify next step", () => {
    const html = render(
      <StockChip
        state="on-order"
        nextStep={<button type="button">أخبرني عند التوفّر</button>}
      />,
    );
    expect(html).toContain("متوفر طلبًا");
    expect(html).toContain("أخبرني عند التوفّر");
  });

  it("renders the built-in notify action when given a href", () => {
    const html = render(<StockChip state="on-order" notifyHref="/notify/42" />);
    expect(html).toContain('href="/notify/42"');
    expect(html).toContain("أخبرني عند التوفّر");
    expect(html).toContain('aria-label="أخبرني عند توفّر هذا الكتاب"');
  });

  it("pairs out-of-print with its successor and announces the full state", () => {
    const html = render(
      <StockChip
        state="out-of-print"
        successorLabel="الطبعة 2024"
        nextStep={<a href="/books/current">انتقل إلى الطبعة الحالية</a>}
      />,
    );
    expect(html).toContain("نفدت");
    expect(html).toContain("نفدت — الطبعة 2024 متوفرة");
    expect(html).toContain("انتقل إلى الطبعة الحالية");
  });

  it("renders the built-in successor action when given a href", () => {
    const html = render(
      <StockChip
        state="out-of-print"
        successorLabel="الطبعة 2024"
        successorHref="/books/current"
      />,
    );
    expect(html).toContain('href="/books/current"');
    expect(html).toContain("الطبعة الحالية ←");
    expect(html).toContain("نفدت — الطبعة 2024 متوفرة");
  });
});

describe("AttributionLine", () => {
  it("distinguishes published-by from distributed-for as one accessible string", () => {
    const published = render(<AttributionLine kind="published-by" />);
    const distributed = render(
      <AttributionLine kind="distributed-for" publisher="مكتبة النجاح" />,
    );

    expect(published).toContain("صدر عن");
    expect(published).toContain("دار الآفاق المغربية للنشر والتوزيع");
    expect(published).toContain('aria-label="صدر عن دار الآفاق المغربية للنشر والتوزيع"');

    expect(distributed).toContain("نُشر لـ");
    expect(distributed).toContain('aria-label="نُشر لـ مكتبة النجاح"');
  });
});

describe("PriceTag", () => {
  it("formats centimes in the legacy badge shape", () => {
    expect(formatPrice(7000)).toBe("70,00");
    expect(formatPrice(1234)).toBe("12,34");
    expect(formatPrice(-500)).toBe("0,00");
    expect(formatPrice(Number.NaN)).toBe("0,00");
  });

  it("renders the amount, currency and spoken label", () => {
    const html = render(<PriceTag centimes={7000} />);
    expect(html).toContain("70,00");
    expect(html).toContain("د.م.");
    expect(html).toContain('aria-label="السعر 70,00 درهم"');
  });
});

describe("Seal", () => {
  it("is decorative unless given a label", () => {
    const decorative = render(<Seal />);
    const labelled = render(<Seal label="ختم دار الآفاق المغربية" />);
    expect(decorative).toContain('aria-hidden="true"');
    expect(labelled).toContain('role="img"');
    expect(labelled).toContain('aria-label="ختم دار الآفاق المغربية"');
    expect(labelled).not.toContain('aria-hidden="true"');
  });
});

describe("EditionPassport", () => {
  const base = { editionNumber: 3, printDate: 2019 };

  it("renders the current badge and no successor link", () => {
    const html = render(<EditionPassport {...base} state="current" />);
    expect(html).toContain("جواز الطبعة");
    expect(html).toContain("الطبعة الحالية");
    expect(html).not.toContain("<a ");
  });

  it("renders a superseded edition with a one-hop successor and archive line", () => {
    const html = render(
      <EditionPassport
        {...base}
        state="superseded"
        archiveYear={2019}
        successor={{ editionNumber: 2024, href: "/books/code-de-procedure" }}
      />,
    );
    expect(html).toContain("غير محدّثة");
    expect(html).toContain('href="/books/code-de-procedure"');
    expect(html).toContain("الطبعة 2024 تحلّ محلّ هذه");
    expect(html).toContain("القانون كما كان عليه في 2019");
    expect(html).toContain(
      'aria-label="الطبعة 2024 تحلّ محلّ هذه — انتقل إلى الطبعة الحالية"',
    );
  });

  it("renders the unlinked state as an archive line without a broken anchor", () => {
    const html = render(
      <EditionPassport {...base} state="unlinked" archiveYear={2019} />,
    );
    expect(html).not.toContain("<a ");
    expect(html).toContain("القانون كما كان عليه في 2019");
    expect(html).toContain("غير محدّثة");
  });

  it("renders out-of-print without a currency badge or successor", () => {
    const html = render(<EditionPassport {...base} state="out-of-print" />);
    expect(html).not.toContain("الطبعة الحالية");
    expect(html).not.toContain("غير محدّثة");
    expect(html).not.toContain("<a ");
  });
});

describe("BookCard", () => {
  const card = (overrides: Partial<Parameters<typeof BookCard>[0]> = {}) => (
    <BookCard
      href="/books/code"
      title="قانون الالتزامات والعقود"
      author="دار الآفاق المغربية"
      priceCentimes={7000}
      stock={{ state: "available" }}
      {...overrides}
    />
  );

  it("links the title, and carries the stock chip and price", () => {
    const html = render(card());
    expect(html).toContain('href="/books/code"');
    expect(html).toContain("قانون الالتزامات والعقود");
    expect(html).toContain("متوفر");
    expect(html).toContain("70,00");
    expect(html).toContain("<article");
    expect(html).toContain("aspect-[2/3]");
  });

  it("renders the placeholder cover without a layout hole", () => {
    const html = render(card());
    expect(html).toContain('role="img"');
    expect(html).toContain("غلاف غير متوفر");
  });

  it("dims an out-of-print cover and exposes the successor path", () => {
    const html = render(
      card({
        coverSrc: "/media/books/1/cover-front.abc.webp",
        stock: {
          state: "out-of-print",
          successorLabel: "الطبعة 2024",
          nextStep: <a href="/books/current">الطبعة الحالية</a>,
        },
      }),
    );
    expect(html).toContain("opacity-60");
    expect(html).toContain("نفدت — الطبعة 2024 متوفرة");
    expect(html).toContain('href="/books/current"');
  });

  it("keeps French titles in LTR without truncating mid-word", () => {
    const html = render(
      card({
        title: "Code de procédure civile",
        titleLang: "fr",
        author: "Dar Al Afak",
        authorLang: "fr",
      }),
    );
    expect(html).toContain('lang="fr"');
    expect(html).toContain('dir="ltr"');
  });
});

describe("ThumbBar", () => {
  it("is a navigation landmark with a 56px primary action and safe-area inset", () => {
    const html = render(
      <ThumbBar
        primaryHref="/books/code/order"
        secondaryHref="/books/code/inside"
        phoneHref="tel:+212522000000"
        fieldMarker="order"
      />,
    );
    expect(html).toContain('<nav aria-label="إجراءات الطلب"');
    expect(html).toContain('data-fr2-field="order"');
    expect(html).toContain('aria-label="اطلب هذا الكتاب"');
    expect(html).toContain("min-h-14");
    expect(html).toContain("env(safe-area-inset-bottom)");
    expect(html).toContain('href="tel:+212522000000"');
    expect(html).toContain("انظر داخله");
    expect(html).toContain("نؤكد طلبك هاتفيًا أو عبر واتساب");
  });

  it("omits the look-inside action when there is no summary", () => {
    const html = render(<ThumbBar primaryHref="/order" />);
    expect(html).not.toContain("انظر داخله");
  });

  it("uses 48px targets in the compact tablet variant", () => {
    const html = render(<ThumbBar primaryHref="/order" compact />);
    expect(html).toContain("min-h-12");
    expect(html).not.toContain("min-h-14");
  });
});

describe("kit colour discipline", () => {
  it("renders no hard-coded hex colours", () => {
    const html = render(
      <div>
        <RecordBlock title="سجل">محتوى</RecordBlock>
        <StockChip state="available" />
        <AttributionLine kind="published-by" />
        <PriceTag centimes={7000} />
        <Seal label="ختم" />
        <EditionPassport
          editionNumber={3}
          printDate={2019}
          state="current"
        />
        <BookCard
          href="/books/code"
          title="كتاب"
          author="دار الآفاق المغربية"
          priceCentimes={7000}
          stock={{ state: "available" }}
        />
        <ThumbBar primaryHref="/order" />
      </div>,
    );
    expect(html).not.toMatch(/#[0-9a-f]{3,8}\b/i);
  });
});
