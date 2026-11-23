/** Arabic strings for one author's page. */
export const authorStrings = {
  breadcrumb: "المؤلفون",
  works: (name: string) => `أعمال ${name}`,
  worksPaged: (name: string, page: number) =>
    `أعمال ${name} — الصفحة ${page}`,
  description: (name: string) =>
    `أعمال ${name} المنشورة عن دار الآفاق المغربية: الطبعات الحالية وحالة التوفّر.`,
  photoAlt: (name: string) => `صورة ${name}`,
  noBio: "لا توجد سيرة مختصرة بعد.",
} as const;
