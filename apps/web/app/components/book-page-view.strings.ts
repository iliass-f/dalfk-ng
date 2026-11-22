/**
 * Arabic copy for the book page (Story 1.6).
 *
 * The nine FR-2 fields are named here as complete sentences so RTL word order
 * is never assembled from fragments at the call site (NFR-18).
 */
export const bookPageStrings = {
  /** Canonical order path — the shop's own phone, never a payment form. */
  phoneHref: "tel:+212522833399",
  whatsappHref: "https://wa.me/212522833399",
  whatsappMessage: (title: string) => `أرغب في طلب كتاب «${title}»`,
  coverAlt: (title: string) => `غلاف كتاب ${title}`,
  coverPlaceholder: "غلاف غير متوفر",
  edition: (editionNumber: number | string) => `الطبعة ${editionNumber}`,
  printDate: (date: string) => `تاريخ الطباعة: ${date}`,
  noPrintDate: "تاريخ الطباعة غير مثبت",
  priceLabel: "السعر الثابت",
  stockUnknown: "حالة المخزون غير محدّثة",
  stockUnknownNext: "اتصل بالمكتبة للتأكد",
  askAvailability: "اسأل عن التوفّر",
  successorLabel: (editionNumber: number | string) => `الطبعة ${editionNumber}`,
  unavailable: "غير متوفرة حاليًا",
  pages: (count: number | string) => `${count} صفحة`,
  isbnLabel: "ردمك",
  dimensionsLabel: "القياس",
  dimensions: (width: number, height: number) => `${width}×${height} مم`,
  authorsLabel: "المؤلفون",
  noAuthor: "دار الأفق",
  breadcrumbBooks: "الكتب",
  metaDescription: (
    title: string,
    author: string,
    editionNumber: number | string,
    year: string,
  ) => `${title} — ${author}. الطبعة ${editionNumber}، ${year}. دار الأفق للنشر والتوزيع.`,
} as const;
