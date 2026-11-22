"""Arabic plain-language failures for the media pipeline (NFR-10).

Every rejection is written for a staff member on the counter tablet: it names
the cause and the next step, never a machine code alone, a stack trace, or the
forbidden generic «حدث خطأ». The machine ``code`` travels alongside for logs and
tests; the UI shows ``message_ar``.
"""

from __future__ import annotations


class MediaError(Exception):
    """A pipeline rejection with an Arabic cause + next step.

    ``cause_ar`` and ``next_step_ar`` are kept separate so the admin can render
    them as two lines; ``message_ar`` is the composed sentence used by any
    surface that has room for one string.
    """

    def __init__(self, code: str, cause_ar: str, next_step_ar: str) -> None:
        self.code = code
        self.cause_ar = cause_ar
        self.next_step_ar = next_step_ar
        super().__init__(self.message_ar)

    @property
    def message_ar(self) -> str:
        return f"{self.cause_ar} {self.next_step_ar}"

    def envelope(self) -> dict[str, dict[str, str]]:
        """The API-ready error envelope (cause + next step, no internals)."""
        return {
            "error": {
                "code": self.code,
                "message_ar": self.message_ar,
                "cause_ar": self.cause_ar,
                "next_step_ar": self.next_step_ar,
            }
        }


EMPTY_FILE = MediaError(
    code="media_empty",
    cause_ar="الملف فارغ.",
    next_step_ar="اختر ملفًا يحتوي على الصورة أو الصفحات المطلوبة.",
)

IMAGE_TOO_LARGE = MediaError(
    code="image_too_large",
    cause_ar="الملف أكبر من 15 ميغابايت.",
    next_step_ar="صوّره من جديد أو اختر ملفًا أصغر.",
)

PDF_TOO_LARGE = MediaError(
    code="pdf_too_large",
    cause_ar="الملف أكبر من 50 ميغابايت.",
    next_step_ar="اختر نسخة أصغر من الملف أو صوّره من جديد.",
)

UNSUPPORTED_TYPE = MediaError(
    code="unsupported_type",
    cause_ar="نوع الملف غير مدعوم.",
    next_step_ar="اختر صورة JPEG أو PNG أو WebP، أو ملف PDF.",
)

CORRUPT_IMAGE = MediaError(
    code="corrupt_image",
    cause_ar="تعذّر قراءة الصورة لأنها تالفة.",
    next_step_ar="أعد تصويرها أو اختر صورة أخرى.",
)

CORRUPT_PDF = MediaError(
    code="corrupt_pdf",
    cause_ar="تعذّر قراءة ملف PDF لأنه تالف.",
    next_step_ar="أعد تصدير الملف أو اختر نسخة أخرى.",
)

ENCRYPTED_PDF = MediaError(
    code="encrypted_pdf",
    cause_ar="ملف PDF محمي بكلمة سر.",
    next_step_ar="أزل الحماية عن الملف ثم أعد المحاولة.",
)

EMPTY_PDF = MediaError(
    code="empty_pdf",
    cause_ar="ملف PDF لا يحتوي على أي صفحة.",
    next_step_ar="اختر ملفًا يحتوي على صفحات الملخّص.",
)

IMAGE_TOO_MANY_PIXELS = MediaError(
    code="image_too_many_pixels",
    cause_ar="أبعاد الصورة كبيرة جدًا.",
    next_step_ar="صوّرها بدقة أقل ثم أعد المحاولة.",
)

MISSING_SOURCE = MediaError(
    code="missing_source",
    cause_ar="لم يعد ملف المصدر موجودًا في مكان الانتظار.",
    next_step_ar="أعد رفع الملف من جديد.",
)

WATERMARK_MISSING = MediaError(
    code="watermark_missing",
    cause_ar="لم تُؤكَّد علامة الحماية على الملف الناتج.",
    next_step_ar="أعد رفع الملف من جديد، وإن تكرر الخطأ أبلغ المسؤول.",
)

INTERNAL_ERROR = MediaError(
    code="media_processing_failed",
    cause_ar="تعذّرت معالجة الملف.",
    next_step_ar="أعد رفع الملف من جديد، وإن تكرر الخطأ أبلغ المسؤول.",
)

INTERRUPTED = MediaError(
    code="media_ingest_interrupted",
    cause_ar="توقفت المعالجة قبل أن تكتمل.",
    next_step_ar="أعد رفع الملف من جديد؛ لن يُنشر أي ملف غير محمي.",
)

JOB_NOT_RETRYABLE = MediaError(
    code="media_job_not_retryable",
    cause_ar="هذه المهمة ليست في حالة تسمح بإعادة المحاولة.",
    next_step_ar="ارفع الملف من جديد بدلًا من إعادة تشغيل هذه المهمة.",
)

RETRY_EXHAUSTED = MediaError(
    code="media_retry_exhausted",
    cause_ar="استُنفدت محاولات معالجة هذا الملف.",
    next_step_ar="أعد رفع الملف من جديد بعد التحقق من سلامته.",
)

CATALOGUE: dict[str, MediaError] = {
    error.code: error
    for error in (
        EMPTY_FILE,
        IMAGE_TOO_LARGE,
        PDF_TOO_LARGE,
        UNSUPPORTED_TYPE,
        CORRUPT_IMAGE,
        CORRUPT_PDF,
        ENCRYPTED_PDF,
        EMPTY_PDF,
        IMAGE_TOO_MANY_PIXELS,
        MISSING_SOURCE,
        WATERMARK_MISSING,
        INTERNAL_ERROR,
        INTERRUPTED,
        JOB_NOT_RETRYABLE,
        RETRY_EXHAUSTED,
    )
}


def from_code(code: str | None) -> MediaError:
    """Return the canonical message for a stored failure code."""
    return CATALOGUE.get(code or "", INTERNAL_ERROR)
