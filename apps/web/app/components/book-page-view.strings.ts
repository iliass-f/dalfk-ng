/**
 * Arabic copy for the book page (Stories 1.6–1.7).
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
  publisherName: "دار الآفاق المغربية للنشر والتوزيع",
  noAuthor: "دار الآفاق المغربية",
  breadcrumbBooks: "الكتب",
  // Story 1.7 — the inspectable book. The artifact is the فهرس scan the
  // legacy site serves (/media/summaries/…/sommaire_*.pdf) — the copy says
  // فهرس, never ملخّص, so the label matches what actually opens.
  descriptionTitle: "عن الكتاب",
  lookInside: "انظر داخله",
  lookInsideAria: "افتح فهرس الكتاب المحمي بعلامة مائية",
  lookInsideError:
    "تعذّر عرض الفهرس الآن. يمكنك الاتصال بالمكتبة وسنقرأ لك ما تحتاجه.",
  lookInsideRetry: "أعد المحاولة",
  summaryLoading: "جارٍ تحميل الفهرس…",
  summaryClose: "أغلق الفهرس",
  summaryDialogLabel: "فهرس الكتاب",
  jacketOpen: (title: string) => `افتح غلاف كتاب ${title} من الداخل`,
  jacketDialogLabel: "غلاف الكتاب",
  jacketClose: "أغلق الغلاف",
  jacketFront: "الغلاف الأمامي",
  jacketBack: "الغلاف الخلفي",
  jacketImageFailed: "تعذّر تحميل صورة الغلاف",
  jacketPrevious: "الصورة السابقة",
  jacketNext: "الصورة التالية",
  jacketZoomIn: "كبّر الصورة",
  jacketZoomOut: "صغّر الصورة",
  jacketZoomReset: "أعد الحجم الأصلي",
  jacketCounter: (current: string, total: string) => `${current} / ${total}`,
  jacketCounterAria: (current: string, total: string) =>
    `الصورة ${current} من ${total}`,
  orCall: "أو اتصل بالمكتبة: 05 22 83 33 99",
  metaDescription: (
    title: string,
    author: string,
    editionNumber: number | string,
    year: string,
  ) => `${title} — ${author}. الطبعة ${editionNumber}، ${year}. دار الآفاق المغربية للنشر والتوزيع.`,
} as const;
