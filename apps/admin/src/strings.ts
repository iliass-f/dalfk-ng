/**
 * The admin's Arabic copy, in one table (Story 2.2).
 *
 * Labels are outcome-named and RTL-first; machine codes never reach a staff
 * member. Nav entries exist only for surfaces whose stories have shipped —
 * the ledger (5.x) and ingest (2.5) are added to this list when they land,
 * never as disabled or dead links first.
 */

export const adminStrings = {
  brand: "دارة الأفق — إدارة الكتب",
  skipToContent: "تجاوز إلى المحتوى",
  primaryNav: "التنقل الرئيسي",
  booksNav: "الكتب",
  statsNav: "الإحصاءات",
  backupsNav: "النسخ الاحتياطي",
  ordersNav: "الطلبات",
  accountsNav: "حسابات الفريق",
  signedInAs: "مسجّل باسم",
  logout: "تسجيل الخروج",
  loginTitle: "دخول فريق دار الآفاق المغربية",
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

/** Story 2.3 — the Arabic-first book/edition editor. */
export const editorStrings = {
  editBook: "تحرير الكتاب",
  loadingEditor: "جارٍ تحميل الكتاب…",
  bookSection: "بيانات الكتاب",
  editionSection: "بيانات الطبعة",
  publicationSection: "النشر والظهور",
  titleAr: "العنوان بالعربية",
  titleFr: "العنوان بالفرنسية",
  description: "الوصف",
  descriptionHint: "يظهر الوصف في صفحة الكتاب بعد تنظيفه من أي محتوى غير مسموح.",
  authors: "المؤلفون",
  addAuthor: "أضف مؤلفًا",
  authorSearch: "ابحث باسم المؤلف",
  noAuthors: "لم يُختر مؤلف بعد.",
  noCategory: "بدون تصنيف",
  clearCategory: "إزالة التصنيف",
  attributionKind: "جهة النشر",
  attributionPublishedBy: "صدر عن دار الآفاق المغربية",
  attributionDistributedFor: "نُشر لجهة أخرى",
  attributionCoPublished: "نشر مشترك",
  attributionName: "اسم الجهة",
  legalRole: "الدور القانوني",
  legalRoleCode: "القانون",
  legalRoleCommentary: "شرح أو تعليق",
  legalRoleDoctrine: "مؤلف فقهي",
  editionNumber: "رقم الطبعة",
  priceMad: "السعر الثابت (د.م.)",
  printDate: "تاريخ الطباعة",
  stockState: "حالة المخزون",
  publishedStockHint: "الطبعة منشورة للزوار، لذا اختر إحدى الحالات الثلاث.",
  isbn: "ISBN",
  pageCount: "عدد الصفحات",
  widthMm: "العرض (مم)",
  heightMm: "الارتفاع (مم)",
  save: "احفظ التعديلات",
  saving: "جارٍ الحفظ…",
  saved: "حُفظت التعديلات.",
  saveFailed: "تعذّر حفظ التعديلات. أعد المحاولة.",
  publish: "انشر الطبعة",
  publishing: "جارٍ النشر…",
  publishBlocked: "حدّد حالة المخزون قبل النشر.",
  saveFirst: "احفظ التعديلات قبل النشر.",
  published: "نُشرت الطبعة. ستظهر للزوار خلال دقيقة إلى ثلاث.",
  clone: "نسخة جديدة",
  cloning: "جارٍ إنشاء النسخة…",
  cloned: "أُنشئت مسودّة الطبعة الجديدة. راجع بياناتها ثم انشرها.",
  cloneHint:
    "تُنشأ مسودّة بالطبعة التالية تحمل المؤلفين والتصنيف والسعر والأبعاد؛ وتبدأ حالة المخزون «غير محدّث».",
  unpublish: "أعدها إلى المسودّة",
  unpublishing: "جارٍ الإرجاع…",
  unpublished: "أُعيدت الطبعة إلى المسودّة.",
  statusPublished: "منشورة للزوار",
  statusDraft: "مسودّة — لا تظهر للزوار",
  rebuildNote: "قد يستغرق ظهور التعديل للزوار من دقيقة إلى ثلاث.",
  noEdition: "لا توجد طبعة لهذا الكتاب بعد؛ يمكنك تعديل بيانات الكتاب فقط.",
  titleRequired: "أدخل عنوان الكتاب بالعربية.",
  titleFrLong: "العنوان الفرنسي طويل جدًا (300 حرف كحد أقصى).",
  attributionNameRequired: "اذكر اسم الجهة التي نُشر الكتاب لها.",
  priceRequired: "أدخل سعرًا صحيحًا أكبر من صفر أو يساوي صفرًا.",
  editionNumberMin: "رقم الطبعة يجب أن يكون 1 أو أكثر.",
  pageCountMin: "عدد الصفحات يجب أن يكون أكبر من صفر.",
  dimensionMin: "الأبعاد يجب أن تكون أكبر من صفر.",
  invalidDate: "تاريخ الطباعة غير صالح.",
  isbnLong: "رقم ISBN طويل جدًا (20 حرفًا كحد أقصى).",
  backToList: "عودة إلى الكتب",
} as const;

/** Story 2.5 — the Scanner Bridge / jacket capture panel. */
export const mediaStrings = {
  section: "أصول الطبعة والماسح الضوئي",
  intro:
    "صوّر الغلافين بهاتف المكتب، وأسقط مسح الملخّص. تُطبَّق علامة الحماية قبل النشر.",
  front: "الغلاف الأمامي",
  back: "الغلاف الخلفي",
  summary: "ملخّص الطبعة",
  captureFront: "صوّر الغلاف الأمامي",
  captureBack: "صوّر الغلاف الخلفي",
  replaceFront: "أعد تصوير الغلاف الأمامي",
  replaceBack: "أعد تصوير الغلاف الخلفي",
  uploading: "جارٍ رفع الملف…",
  queued: "وصل الملف وبدأت المعالجة.",
  processing: "جارٍ المعالجة…",
  done: "تمّت المعالجة",
  failed: "تعذّرت المعالجة",
  watermarkVerified: "علامة الحماية ظاهرة في الملف",
  watermarkPending: "تُطبَّق علامة الحماية أثناء المعالجة…",
  noImage: "لم تُرفع صورة بعد.",
  dropTitle: "أسقط مسح الملخّص هنا",
  dropHint:
    "ملف PDF حتى 50 ميغابايت. لا يُعرض الملخّص لأي زائر قبل تطبيق علامة الحماية.",
  choosePdf: "اختر ملف PDF",
  replacePdf: "استبدل الملخّص",
  previewSummary: "معاينة الملخّص المحمي",
  openPreview: "افتح المعاينة في تبويب جديد",
  noSummary: "لم يُرفع ملخّص بعد.",
  jobsTitle: "مهام المعالجة",
  emptyJobs: "لا مهام معالجة بعد.",
  attempts: (attempts: number, max: number) =>
    `المحاولة ${attempts} من ${max}`,
  retry: "أعد المحاولة",
  retrying: "جارٍ الإعادة…",
  retryExhausted: "استُنفدت المحاولات. أعد رفع الملف من جديد.",
  jobFront: "غلاف أمامي",
  jobBack: "غلاف خلفي",
  jobSummary: "ملخّص",
  cause: "السبب:",
  nextStep: "الخطوة التالية:",
  loading: "جارٍ تحميل أصول الطبعة…",
  retryQueued: "أُعيدت المهمة إلى قائمة المعالجة.",
  reload: "أعد تحميل الأصول",
  genericError: "تعذّر إكمال العملية. أعد المحاولة.",
} as const;



/** Only shipped surfaces may be navigable (Story 2.2 acceptance). */
export const ADMIN_NAV_ITEMS = [
  { to: "/books", label: adminStrings.booksNav },
  { to: "/orders", label: adminStrings.ordersNav },
  { to: "/stats", label: adminStrings.statsNav },
  { to: "/backups", label: adminStrings.backupsNav },
] as const;

/** Manager-only entries; the shell renders these only with the flag. */
export const ADMIN_MANAGER_NAV_ITEMS = [
  { to: "/accounts", label: adminStrings.accountsNav },
] as const;


/** Story 2.6 — the manager roster. One flag, no access tree. */
export const accountsStrings = {
  title: "حسابات الفريق",
  intro:
    "أنشئ حسابات المساعدين وأوقفها، وأعد إصدار رمز الدخول عند فقدان الهاتف. كل إجراء يُسجَّل باسمك.",
  createTitle: "حساب مساعد جديد",
  nameLabel: "اسم الحساب",
  namePlaceholder: "اكتب اسمًا واضحًا، مثل nadia",
  create: "أنشئ الحساب",
  creating: "جارٍ الإنشاء…",
  listTitle: "الحسابات",
  active: "نشط",
  inactive: "موقوف",
  managerBadge: "مدير",
  youBadge: "أنت",
  lastLogin: "آخر دخول:",
  neverLoggedIn: "لم يدخل بعد.",
  reissue: "أعد إصدار رمز الدخول",
  reissuing: "جارٍ الإصدار…",
  deactivate: "أوقف الحساب",
  deactivating: "جارٍ الإيقاف…",
  selfDeactivateHint: "لا يمكنك إيقاف حسابك أنت.",
  confirmDeactivate: (name: string) =>
    `إيقاف حساب ${name}؟ لن يستطيع الدخول بعد الآن، وستتوقف جلسته الحالية.`,
  confirmReissue: (name: string) =>
    `إعادة إصدار رمز ${name}؟ سيتوقف رمز الهاتف القديم فورًا.`,
  confirm: "نعم، تابع",
  cancel: "إلغاء",
  qrTitle: "رمز التسجيل",
  qrHint:
    "امسح هذا الرمز في Google Authenticator على هاتف الموظف الآن. لن يُعرض مرة أخرى.",
  qrAlt: (name: string) => `رمز تسجيل حساب ${name}`,
  closeQr: "أغلق الرمز",
  empty: "لا حسابات بعد.",
  created: (name: string) => `أُنشئ حساب ${name}. امسح رمزه الآن.`,
  deactivated: (name: string) => `أُوقف حساب ${name}.`,
  reissued: (name: string) => `أُصدر رمز جديد لحساب ${name}.`,
  errorGeneric: "تعذّر إتمام الطلب. أعد المحاولة.",
  loading: "جارٍ تحميل الحسابات…",
} as const;

/** Story 2.7 — the owner's magic-link recovery copy. */
export const recoveryStrings = {
  forgot: "نسيت رمز المالك؟",
  backToLogin: "العودة إلى الدخول",
  title: "استعادة دخول المالك",
  intro:
    "أدخل اسم حساب المالك. سيصل رابط صالح لدقائق إلى بريده المسجّل، ويعمل مرة واحدة.",
  accountName: "اسم حساب المالك",
  send: "أرسل رابط الاستعادة",
  sending: "جارٍ الإرسال…",
  sentTitle: "تحقّق من بريد دار الآفاق المغربية",
  sent: "إذا كان الحساب مالكًا وبريده مسجّلًا، فسيصل رابط استعادة صالح لدقائق. افتحه خلال خمس عشرة دقيقة.",
  consumeTitle: "فتح رابط الاستعادة",
  missingToken: "رابط الاستعادة غير مكتمل. اطلب رابطًا جديدًا من شاشة الدخول.",
  consumeFailed: "تعذّر استخدام رابط الاستعادة.",
  goToLogin: "العودة إلى شاشة الدخول",
  accountRequired: "أدخل اسم حساب المالك أولًا.",
  generic: "تعذّر إتمام الطلب. أعد المحاولة.",
} as const;

/**
 * Story 4.2 — the stats surface. Plain records from the shop's own event log:
 * no charts, no counters that pretend to be a dashboard, and no raw machine
 * event names in front of staff.
 */
export const statsStrings = {
  title: "الإحصاءات",
  intro:
    "أرقام المتجر من سجلّه الخاص: استخدام الصفحات وحركة الكتالوج. لا متتبّعات خارجية.",
  analyticsTitle: "أحداث الاستخدام",
  catalogTitle: "حركة الكتالوج",
  eventHeader: "الحدث",
  countHeader: "العدد",
  lastHeader: "آخر مرة",
  total: (count: number) => `${count} إجمالًا`,
  emptyAnalytics:
    "لا توجد أحداث استخدام بعد. ستظهر هنا مع أول نقرة تواصل أو مسح رمز.",
  emptyCatalog: "لا تغييرات مسجّلة بعد.",
  loading: "جارٍ تحميل الإحصاءات…",
  generatedAt: "وقت القراءة:",
  unknownEvent: "نشاط آخر",
} as const;

/** Story 4.3 — the owner's backup status screen. */
export const backupStrings = {
  title: "النسخ الاحتياطي",
  intro:
    "نسخة يومية من قاعدة البيانات والوسائط، تُرفع إلى OneDrive، مع اختبار استعادة أسبوعي. لا تحتاج إلى مطوّر.",
  lastBackupTitle: "آخر نسخة ناجحة",
  nextRunTitle: "التشغيل القادم",
  restoreTitle: "آخر اختبار استعادة",
  offsiteTitle: "النسخة خارج الخادم",
  failureTitle: "الأعطال",
  retentionTitle: "مدة الاحتفاظ",
  noBackup: "لا نسخة احتياطية بعد.",
  noRestoreTest: "لم يُجرَّ اختبار الاستعادة بعد.",
  noOffsiteYet: "لم تُرفع نسخة إلى OneDrive بعد.",
  noFailures: "لا أعطال مسجّلة.",
  backupSummary: (bytes: string, books: number) =>
    `الحجم ${bytes}، وتشمل ${books} كتابًا.`,
  restoreSuccess: (books: number, checked: number, readable: number) =>
    `نجح اختبار الاستعادة: ${books} كتابًا، و${readable} من ${checked} ملخّصًا فُتحت سليمة.`,
  restoreFailed: (readable: number, checked: number) =>
    `فشل اختبار الاستعادة: ${readable} من ${checked} ملخّصًا فقط فُتحت سليمة.`,
  nextRun: (when: string) => `التشغيل القادم: ${when}.`,
  offsiteOk: "آخر رفع إلى OneDrive نجح.",
  offsiteFailed: "آخر رفع إلى OneDrive فشل.",
  retention: (local: number, offsite: number) =>
    `على الخادم ${local} أيام، وعلى OneDrive ${offsite} يومًا.`,
  countLine: (count: number) => `${count} نسخة محفوظة`,
  loading: "جارٍ تحميل حالة النسخ الاحتياطي…",
  generatedAt: "وقت القراءة:",
  unknown: "—",
} as const;

/** Story 5.1 — the Order Ledger and its inline quick-add row. */
export const ledgerStrings = {
  title: "سجل الطلبات",
  intro:
    "كل الطلبات في مكان واحد: الويب والواتساب والهاتف. سجّل طلب المكالمة من هنا دون مغادرة الصفحة.",
  quickAddTitle: "أضف طلبًا",
  quickAddHint:
    "اكتب عنوان الكتاب أو اختره من القائمة؛ إن لم يكن مسجّلًا فاكتبه كما هو. السعر بالدرهم والكمية بالنسخ.",
  titleLabel: "عنوان الكتاب",
  titlePlaceholder: "ابحث أو اكتب عنوان الكتاب",
  quantityLabel: "الكمية",
  priceLabel: "السعر (د.م.)",
  phoneLabel: "الهاتف",
  phonePlaceholder: "06X XX XX XX",
  cityLabel: "المدينة",
  cityPlaceholder: "المدينة",
  noteLabel: "ملاحظة",
  notePlaceholder: "متى يتصل؟ أي تفصيل يفيد التجهيز",
  sourceLabel: "مصدر الطلب",
  sourcePhone: "هاتف",
  sourceWhatsapp: "واتساب",
  add: "أضف",
  adding: "جارٍ الإضافة…",
  empty: "لا توجد طلبات اليوم",
  emptyHint: "أول طلب يصل اليوم سيظهر هنا، والصف جاهز دائمًا.",
  duplicate: "هل هذا الطلب موجود؟",
  duplicateHint: "سُجّل طلب لنفس الرقم قبل قليل.",
  confirmDuplicate: "نعم، أضف طلبًا آخر",
  cancel: "إلغاء",
  totalLabel: "المجموع",
  createdLabel: "وصل",
  callCustomer: "اتصل بالعميل",
  callAria: (phone: string) => `اتصل بالعميل على الرقم ${phone}`,
  whatsappCustomer: "راسل العميل على واتساب",
  whatsappAria: (phone: string) => `راسل العميل على واتساب على الرقم ${phone}`,
  returningCustomer: (count: number) =>
    `عميل عائد — ${count === 1 ? "طلب واحد" : count === 2 ? "طلبان" : count <= 10 ? `${count} طلبات` : `${count} طلبًا`}`,
  historyTitle: "طلبات أخرى لهذا الرقم",
  historyMeta: (total: string, state: string, when: string) =>
    `${total} · ${state} · ${when}`,
  sourceWeb: "ويب",
  stateNew: "جديد",
  stateContacted: "تم التواصل",
  statePrepared: "تم التجهيز",
  stateDone: "تم",
  stateCancelled: "ملغى",
  listTitle: "طلبات اليوم",
  count: (count: number) => `${count} طلبًا`,
  loading: "جارٍ تحميل الطلبات…",
  genericError: "تعذّر إتمام الطلب. أعد المحاولة.",
  requiredTitle: "أدخل عنوان الكتاب.",
  requiredPhone: "أدخل رقم هاتف صحيحًا.",
  quantityHint: "1 على الأقل.",
  priceHint: "اكتب 0 إذا كان السعر غير محدد.",
  stateGroupLabel: "حالة الطلب",
  stale: "متأخر",
  staleAnnounce: (title: string) =>
    `طلب متأخر: ${title}. لم يُتواصل معه منذ أكثر من أربع ساعات عمل.`,
  cancelTitle: "إلغاء الطلب",
  cancelReason: "سبب الإلغاء",
  cancelReasonPlaceholder: "العميل ألغى، الكتاب غير متوفر…",
  cancelConfirm: "تأكيد الإلغاء",
  cancelHint: "سبب الإلغاء مطلوب ويُسجَّل باسمك.",
  cancelReasonRequired: "اذكر سبب الإلغاء أولًا.",
  refreshing: "جارٍ تحديث الطلبات…",
  stateAt: (label: string, when: string) => `${label}: ${when}`,
  customerToolsTitle: "بيانات العميل",
  customerNameLabel: "الاسم",
  copyCustomer: "انسخ بيانات العميل",
  copied: "نُسخت بيانات العميل.",
  copyFailed: "تعذّر النسخ. حدّد البيانات يدويًا.",
  correctCustomer: "صحّح بيانات العميل",
  saveCorrection: "احفظ التصحيح",
  savingCorrection: "جارٍ الحفظ…",
  deleteCustomer: "احذف بيانات العميل",
  deleteCustomerWarning:
    "سيُحذف الاسم والهاتف والمدينة والملاحظة نهائيًا من هذا الطلب في قاعدة البيانات. لا يمكن التراجع، وتبقى إحصاءات البيع فقط.",
  deleteCustomerConfirm: "احذف البيانات نهائيًا",
  anonymizedBadge: "بيانات العميل محذوفة",
  anonymizedHint:
    "لا يمكن الاتصال أو المراسلة من هذا الطلب بعد الحذف؛ يبقى سجل البيع مجهولًا.",
  phoneMissing: "لا رقم هاتف",
} as const;

const STATE_WORDS: Record<string, string> = {
  new: ledgerStrings.stateNew,
  contacted: ledgerStrings.stateContacted,
  prepared: ledgerStrings.statePrepared,
  done: ledgerStrings.stateDone,
  cancelled: ledgerStrings.stateCancelled,
};

/** The shop's state word for a machine value; unknown values stay visible. */
export function orderStateLabel(state: string): string {
  return STATE_WORDS[state] ?? state;
}

/**
 * Story 5.7 — the printed packing slip (FR-24). One sheet a preparer can use
 * at the shelf: lines and quantities, the customer's city and note, the
 * computed total as guidance, and the shop's own contact details.
 */
export const slipStrings = {
  printAction: "طباعة وصل الإرسال",
  printAria: (title: string) => `طباعة وصل الإرسال — ${title}`,
  title: "وصل إرسال",
  shop: "دار الآفاق المغربية",
  shopPhone: "05 22 83 33 99",
  shopPhoneHref: "tel:+212522833399",
  shopWhatsapp: "راسل الدار على واتساب",
  shopWhatsappHref: "https://wa.me/212522833399",
  orderNumber: (id: number) => `رقم الطلب: ${id}`,
  createdAt: (when: string) => `تاريخ الطلب: ${when}`,
  state: (label: string) => `الحالة: ${label}`,
  customerTitle: "العميل",
  customerName: "الاسم",
  customerPhone: "الهاتف",
  customerCity: "المدينة",
  customerNote: "ملاحظة",
  noNote: "لا ملاحظة",
  itemsTitle: "الكتب المطلوبة",
  columnBook: "الكتاب",
  columnQuantity: "الكمية",
  columnUnit: "سعر الوحدة",
  columnLine: "المجموع",
  total: "المجموع",
  totalHint:
    "المجموع للتوجيه عند التجهيز — لا يُدفع على الموقع، ونتصل بالعميل لتأكيد الطلب.",
  print: "اطبع الوصل",
  back: "العودة إلى السجل",
  customerDeleted: "بيانات العميل محذوفة",
} as const;

const EVENT_LABELS: Record<string, string> = {
  // Product events (analytics_events), from later epics too.
  contact_tap: "نقرة تواصل",
  qr_scan: "مسح رمز QR",
  campaign_landing: "زيارة حملة",
  search_inside: "بحث داخل الكتاب",
  // Catalog/account activity (change_log).
  edition_published: "نشر طبعة",
  edition_cloned: "نسخ طبعة",
  edition_superseded: "استبدال طبعة",
  stock_changed: "تغيّر المخزون",
  media_ingested: "إدخال وسائط",
  media_ingest_queued: "وسائط في الانتظار",
  media_ingest_failed: "فشل إدخال وسائط",
  media_ingest_retried: "إعادة محاولة وسائط",
  media_audit_completed: "تدقيق الوسائط",
  user_created: "إنشاء حساب",
  user_deactivated: "إيقاف حساب",
  totp_re_issued: "إعادة إصدار رمز",
  owner_credentials_updated: "تحديث بيانات المالك",
  admin_frozen: "تجميد الإدارة",
  admin_unfrozen: "فك تجميد الإدارة",
  site_asset_updated: "تحديث أصل الموقع",
};

/** Staff never see a snake_case machine name. */
export function eventLabel(event: string): string {
  return EVENT_LABELS[event] ?? statsStrings.unknownEvent;
}
