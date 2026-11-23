/**
 * Arabic copy for legal-structure search (Story 1.9). Group names are the
 * law's structure, not generic tags: the code, its commentaries, related
 * doctrine.
 */
import type { LegalRole } from "~/lib/listing-types";

export const searchStrings = {
  label: "ابحث في فهرس الكتب",
  placeholder: "ابحث عن قانون أو شرح أو مؤلف",
  submit: "ابحث",
  open: "افتح البحث",
  title: "البحث في الفهرس",
  intro: "ابحث باسم القانون أو الشارح أو الموضوع. تُعرض النتائج بحسب بنية القانون.",
  prompt: "اكتب اسم قانون أو موضوعًا للبحث.",
  error: "تعذّر إجراء البحث الآن. حاول مرة أخرى.",
  rateLimited: "طلبات بحث كثيرة. انتظر قليلًا ثم أعد المحاولة.",
  retry: "أعد المحاولة",
  resultsFor: (query: string) => `نتائج البحث عن «${query}»`,
  resultCount: (count: number) => (count === 1 ? "نتيجة واحدة" : `${count} نتيجة`),
  noResults: (query: string) => `لا نتائج لـ «${query}»`,
  noResultsHint: "جرّب صياغة أخرى، أو ابدأ من إحدى هذه الفئات:",
  browse: "تصفّح كل الكتب",
  // Story 1.16 — the type-ahead combobox.
  suggestionsLabel: "اقتراحات البحث",
  suggestLoading: "جارٍ البحث…",
  suggestEmpty: "لا اقتراحات مطابقة.",
  suggestError: "تعذّر جلب الاقتراحات الآن.",
  suggestBookType: "كتاب",
  suggestAuthorType: "مؤلف",
  suggestedLabel: "فئات مقترحة",
  groupLabels: {
    code: "النصوص القانونية",
    commentary: "الشروح والتعليقات",
    doctrine: "الفقه والمراجع",
  } satisfies Record<LegalRole, string>,
  groupCount: (count: number) =>
    count === 1 ? "نتيجة واحدة" : `${count} نتيجة`,
  metaDescription: (query: string) =>
    `نتائج البحث عن «${query}» في فهرس دار الآفاق المغربية القانوني، مجموعة بحسب بنية القانون.`,
} as const;
