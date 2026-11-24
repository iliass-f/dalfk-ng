/**
 * Arabic copy for the one-screen checkout (Story 5.5, NFR-18, DR-4).
 *
 * Every sentence frames the order as a request a human will confirm: no
 * payment, no account, no instant fulfilment. Labels are complete words so RTL
 * order is never assembled from fragments.
 */
export const checkoutStrings = {
  title: "إتمام الطلب",
  intro: "راجع سلّتك، ثم اترك بياناتك. نتصل بك لتأكيد الطلب — لا دفع على الموقع.",
  summaryTitle: "ملخّص الطلب",
  summaryItems: (count: number) => `${count} كتب`,
  unitPrice: (amount: string) => `${amount} د.م.`,
  total: "المجموع",
  whatsapp: "أرسل الطلب على واتساب",
  whatsappHref: "https://wa.me/212522833399",
  whatsappIntro: "أرغب في طلب الكتب التالية:",
  whatsappLine: (title: string, quantity: string) => `• ${title} × ${quantity}`,
  whatsappTotal: (amount: string) => `المجموع: ${amount} د.م.`,
  nameLabel: "الاسم الكامل",
  namePlaceholder: "الاسم كما تحب أن نناديك به",
  nameRequired: "أدخل الاسم الكامل.",
  phoneLabel: "رقم الهاتف",
  cityLabel: "المدينة",
  cityPlaceholder: "المدينة أو الحي",
  cityRequired: "أدخل المدينة.",
  noteLabel: "ملاحظة (اختياري)",
  notePlaceholder: "مثال: الطلب لصديق، أو وقت مناسب للاتصال",
  submit: "إرسال الطلب",
  submitting: "جارٍ الإرسال…",
  formHint: "نؤكد كل طلب هاتفيًا. لا دفع على الموقع ولا حساب مطلوب.",
  genericError: "تعذّر إرسال الطلب. تحقّق من اتصالك ثم أعد المحاولة.",
  rateLimited:
    "تلقّينا طلبات كثيرة من هذا الجهاز. انتظر دقيقة ثم أعد المحاولة.",
  emptyTitle: "سلّتك فارغة",
  emptyHint: "أضف كتابًا أو أكثر من التصفّح، ثم عد إلى هنا.",
  browse: "تصفّح الإصدارات",
  loading: "جارٍ تجهيز سلّتك…",
  confirmationTitle: "تم إرسال الطلب",
  confirmationNote: "لا دفع على الموقع. نتصل بك لتأكيد الطلب.",
  promise: (phone: string) => `طلبك أُرسل. سنتصل بك اليوم على الرقم ${phone}.`,
} as const;
