/**
 * Root chrome strings. NFR-18 applies to the document shell too: no Arabic
 * literal is written into a component file when it belongs in a string table.
 */
export const rootStrings = {
  skipToContent: "تخطَّ إلى المحتوى",
  errorTitle: "تعذّر عرض الصفحة",
  errorMessage: "تعذّر عرض هذه الصفحة. حاول مرة أخرى.",
  notFoundTitle: "الصفحة غير موجودة",
  notFoundMessage: "الصفحة التي تبحث عنها غير موجودة.",
} as const;
