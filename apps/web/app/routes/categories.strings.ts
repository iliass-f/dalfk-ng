/** Arabic strings for the category index. */
export const categoriesStrings = {
  breadcrumb: "الفئات",
  title: "الفئات القانونية",
  description:
    "فئات دار الآفاق المغربية القانونية: القانون المدني، الالتزامات، الأسرة، الأعمال، الشغل، المساطر، والضريبي.",
  intro: "اختر فرعًا من فروع القانون لتصل إلى كتبه.",
  count: (count: number) =>
    count === 1 ? "كتاب واحد" : `${count} كتب`,
  empty: "لا توجد فئات بعد. عد قريبًا.",
} as const;
