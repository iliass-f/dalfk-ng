import { toArabicDigits } from "~/lib/format";

/**
 * Arabic copy for the cart (Story 5.4, NFR-18).
 *
 * Counts use the Arabic plural forms rather than a bare numeral, and every
 * interactive control names its outcome («احذف «كذا»», not «زر»). The tray is
 * a request: no sentence may imply payment, an account, or instant fulfilment
 * (DR-4).
 */
export function arabicBookCount(count: number): string {
  if (count <= 0) {
    return "لا كتب";
  }
  if (count === 1) {
    return "كتاب واحد";
  }
  if (count === 2) {
    return "كتابان";
  }
  return count <= 10
    ? `${toArabicDigits(count)} كتب`
    : `${toArabicDigits(count)} كتابًا`;
}

export const cartStrings = {
  trigger: "السلة",
  triggerAria: "افتح السلة",
  announcement: (count: number) => `السلة: ${arabicBookCount(count)}`,
  addLabel: "اطلبه الآن",
  addAria: (title: string) => `أضف «${title}» إلى السلة`,
  sheetTitle: "سلّتك",
  sheetClose: "أغلق السلة",
  sheetCount: arabicBookCount,
  empty: "سلّتك فارغة",
  emptyHint: "اجمع الكتب التي تريدها، ثم أتمم الطلب في خطوة واحدة.",
  browse: "تصفّح الإصدارات",
  quantity: "الكمية",
  decrease: (title: string) => `أنقص كمية «${title}»`,
  increase: (title: string) => `زد كمية «${title}»`,
  remove: (title: string) => `احذف «${title}»`,
  removeLabel: "احذف",
  coverAlt: (title: string) => `غلاف «${title}»`,
  lineTotal: (title: string) => `مجموع «${title}»`,
  total: "المجموع",
  checkout: "إتمام الطلب",
  checkoutNote: "نؤكد طلبك هاتفيًا بعد إرساله. لا دفع على الموقع.",
  continueBrowsing: "متابعة التصفّح",
} as const;
