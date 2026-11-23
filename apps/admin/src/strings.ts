/**
 * The admin's Arabic copy, in one table (Story 2.2).
 *
 * Labels are outcome-named and RTL-first; machine codes never reach a staff
 * member. Nav entries exist only for surfaces whose stories have shipped —
 * the ledger (5.x), stats (4.2), ingest (2.5) and accounts (2.6) are added to
 * this list when they land, never as disabled or dead links first.
 */

export const adminStrings = {
  brand: "دارة الأفق — إدارة الكتب",
  skipToContent: "تجاوز إلى المحتوى",
  primaryNav: "التنقل الرئيسي",
  booksNav: "الكتب",
  signedInAs: "مسجّل باسم",
  logout: "تسجيل الخروج",
  loginTitle: "دخول فريق دار الأفق",
  loginIntro:
    "أدخل اسم حسابك والرمز المكوّن من ستة أرقام من تطبيق Google Authenticator.",
  accountName: "اسم الحساب",
  code: "رمز التحقق",
  ownerPassword: "كلمة مرور المالك",
  ownerMode: "دخول المالك",
  staffMode: "دخول الموظفين",
  signingIn: "جارٍ الدخول…",
  signIn: "دخول",
  booksTitle: "الكتب",
  booksIntro: "كل الكتب في الكتالوج، بما فيها المسودّات.",
  searchLabel: "ابحث في الكتب أو المؤلفين",
  searchPlaceholder: "عنوان كتاب أو اسم مؤلف",
  search: "بحث",
  clearSearch: "عرض كل الكتب",
  loading: "جارٍ تحميل الكتب…",
  refreshing: "جارٍ التحديث…",
  emptyTitle: "لا كتب تطابق بحثك.",
  emptyBody: "جرّب كلمة أقصر أو اعرض كل الكتب.",
  noCategory: "دون تصنيف",
  noAuthor: "دون مؤلف",
  noEdition: "لا توجد طبعة",
  edition: "الطبعة",
  category: "التصنيف",
  status: "الحالة",
  stockUnknown: "غير محدّث",
  stockAvailable: "متوفر",
  stockOnOrder: "متوفر طلبًا",
  stockOutOfPrint: "نفدت",
  published: "منشور",
  draft: "مسودّة",
  previous: "السابق",
  next: "التالي",
  paginationNav: "تصفّح الصفحات",
  pageOf: (page: number, total: number) => `الصفحة ${page} من ${total}`,
  bookCount: (count: number) => `${count} كتابًا`,
  errorTitle: "تعذّر تحميل الصفحة",
  retry: "أعد المحاولة",
  backToBooks: "عودة إلى الكتب",
  notFound: "الصفحة غير موجودة.",
  genericError: "تعذّر إتمام الطلب. أعد المحاولة بعد لحظات.",
  sessionExpired: "انتهت الجلسة. سجّل الدخول من جديد.",
} as const;

/** Only shipped surfaces may be navigable (Story 2.2 acceptance). */
export const ADMIN_NAV_ITEMS = [
  { to: "/books", label: adminStrings.booksNav },
] as const;
