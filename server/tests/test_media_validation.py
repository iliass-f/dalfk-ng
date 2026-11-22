"""NFR-10 gates: content sniffing, limits, and Arabic rejection messages.

The tests are about the boundary, not the happy path: a renamed executable, a
truncated JPEG, a password-protected PDF, a decompression bomb and an oversize
file must all be refused before anything is stored, with a message a staff
member can act on.
"""

from __future__ import annotations

from io import BytesIO

import pikepdf
import pytest
from app.services.media import errors, validation
from PIL import Image

from media_helpers import cover_image_bytes, summary_pdf_bytes


def _arabic(text: str) -> bool:
    return any("\u0600" <= char <= "\u06ff" for char in text)


def test_magic_bytes_identify_every_supported_type() -> None:
    assert validation.sniff_media_type(cover_image_bytes()) == "png"
    assert validation.sniff_media_type(cover_image_bytes(with_exif=True)) == "jpeg"
    assert validation.sniff_media_type(summary_pdf_bytes()) == "pdf"

    webp = BytesIO()
    Image.new("RGB", (10, 10)).save(webp, format="WEBP")
    assert validation.sniff_media_type(webp.getvalue()) == "webp"


def test_disguised_and_empty_files_are_refused_before_storage() -> None:
    with pytest.raises(errors.MediaError) as empty:
        validation.validate_upload("cover_front", b"")
    assert empty.value.code == "media_empty"

    with pytest.raises(errors.MediaError) as disguised:
        validation.validate_upload("cover_front", b"#!/bin/sh\necho not an image\n")
    assert disguised.value.code == "unsupported_type"
    assert _arabic(disguised.value.message_ar)
    assert "حدث خطأ" not in disguised.value.message_ar


def test_pdf_uploaded_as_a_cover_is_refused() -> None:
    with pytest.raises(errors.MediaError) as exc_info:
        validation.validate_upload("cover_front", summary_pdf_bytes())
    assert exc_info.value.code == "unsupported_type"

    with pytest.raises(errors.MediaError) as pdf_kind:
        validation.validate_upload("summary", cover_image_bytes())
    assert pdf_kind.value.code == "unsupported_type"


def test_oversize_limits_name_the_limit_and_the_next_step(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(validation, "MAX_IMAGE_BYTES", 10)
    with pytest.raises(errors.MediaError) as image_error:
        validation.validate_upload("cover_front", cover_image_bytes())
    assert image_error.value.code == "image_too_large"
    assert "15" in image_error.value.cause_ar
    assert _arabic(image_error.value.next_step_ar)

    monkeypatch.setattr(validation, "MAX_PDF_BYTES", 10)
    with pytest.raises(errors.MediaError) as pdf_error:
        validation.validate_upload("summary", summary_pdf_bytes())
    assert pdf_error.value.code == "pdf_too_large"
    assert "50" in pdf_error.value.cause_ar


def test_corrupt_and_truncated_files_are_refused() -> None:
    good = cover_image_bytes()
    with pytest.raises(errors.MediaError) as exc_info:
        validation.validate_image(good[: len(good) // 3])
    assert exc_info.value.code == "corrupt_image"

    pdf = summary_pdf_bytes()
    with pytest.raises(errors.MediaError) as pdf_error:
        validation.validate_pdf(pdf[:100])
    assert pdf_error.value.code == "corrupt_pdf"


def test_encrypted_pdf_is_refused_with_a_clear_instruction() -> None:
    pdf = pikepdf.new()
    pdf.add_blank_page(page_size=(595, 842))
    buffer = BytesIO()
    pdf.save(buffer, encryption=pikepdf.Encryption(owner="owner", user="user", R=6))

    with pytest.raises(errors.MediaError) as exc_info:
        validation.validate_pdf(buffer.getvalue())
    assert exc_info.value.code == "encrypted_pdf"
    assert "كلمة سر" in exc_info.value.cause_ar


def test_pdf_without_pages_is_refused() -> None:
    pdf = pikepdf.new()
    buffer = BytesIO()
    pdf.save(buffer)

    with pytest.raises(errors.MediaError) as exc_info:
        validation.validate_pdf(buffer.getvalue())
    assert exc_info.value.code == "empty_pdf"


def test_pixel_bomb_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(validation, "MAX_IMAGE_PIXELS", 100)
    with pytest.raises(errors.MediaError) as exc_info:
        validation.validate_image(cover_image_bytes(200, 200))
    assert exc_info.value.code == "image_too_many_pixels"


def test_every_error_envelope_is_arabic_cause_plus_next_step() -> None:
    envelope = errors.IMAGE_TOO_LARGE.envelope()["error"]
    assert set(envelope) == {"code", "message_ar", "cause_ar", "next_step_ar"}
    assert _arabic(envelope["message_ar"])
    assert envelope["message_ar"].startswith(envelope["cause_ar"])
    assert "حدث خطأ" not in envelope["message_ar"]


def test_arabic_messages_never_leak_a_stack_trace() -> None:
    for error in errors.CATALOGUE.values():
        assert "Traceback" not in error.message_ar
        assert "Error:" not in error.message_ar
        assert "حدث خطأ" not in error.message_ar
