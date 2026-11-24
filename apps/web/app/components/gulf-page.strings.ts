/**
 * Arabic copy for the Gulf welcome mat (Story 5.8, FR-25).
 *
 * The framing is a request, not a checkout: a conversation starts, the shop
 * quotes shipping for that specific order, and payment (bank transfer) comes
 * only after confirmation — never on the site (DR-4).
 */
export const gulfStrings = {
  title: "الطلب من دول الخليج",
  intro:
    "نشحن كتب دار الآفاق إلى دول مجلس التعاون الخليجي. الطلب يبدأ برسالة، ونؤكد معك الكتب والشحن قبل أي شيء.",
  stepsTitle: "كيف تطلب",
  steps: [
    "راسلنا على واتساب أو بالبريد بقائمة الكتب التي تريدها.",
    "نرسل لك عرض سعر يشمل الشحن لهذا الطلب.",
    "بعد موافقتك يتم الدفع بتحويل بنكي، ثم نشحن الطلب.",
  ],
  contactTitle: "تواصل معنا",
  whatsapp: "راسلنا على واتساب",
  whatsappAria: "افتح محادثة واتساب مع دار الآفاق المغربية",
  whatsappHref: "https://wa.me/212522833399",
  whatsappMessage:
    "السلام عليكم، أرغب في طلب كتب من دار الآفاق المغربية — دول الخليج.",
  email: "راسلنا بالبريد",
  emailAria: (email: string) => `أرسل رسالة بريد إلى ${email}`,
  emailSubject: "طلب كتب — دول الخليج",
  emailAddressLabel: "البريد الإلكتروني:",
  beforeTitle: "قبل أن تراسلنا",
  before: [
    "عناوين الكتب والكميات التي تريدها.",
    "بلدك ومدينتك.",
    "رقم هاتفك للتواصل.",
  ],
  framing:
    "نؤكد الطلب والتكلفة والشحن قبل أي تحويل — لا دفع على الموقع، ولا حساب مطلوب.",
  browse: "تصفّح الإصدارات",
  metaTitle: "الطلب من دول الخليج — دار الآفاق المغربية",
  metaDescription:
    "كيف تطلب كتب دار الآفاق من دول الخليج: واتساب أو بريد، عرض سعر شحن لكل طلب، وتحويل بنكي بعد التأكيد.",
} as const;
