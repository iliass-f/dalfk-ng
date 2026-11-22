"""Content-based upload validation (NFR-10).

The filename and the browser-declared MIME type are never trusted: the first
bytes decide. Limits are enforced twice — cheaply at submission (so staff get
an immediate Arabic message) and again inside the worker (so a queued job that
was tampered with in staging still cannot pass).

* Images: JPEG / PNG / WebP, ≤ 15 MB, parse-verified by Pillow, bounded pixel
  count so a decompression bomb cannot exhaust the 2 GB droplet.
* PDFs: ≤ 50 MB, parse-verified by pikepdf, unencrypted, at least one page.
"""

from __future__ import annotations

from io import BytesIO
from typing import Literal

import pikepdf
from PIL import Image, UnidentifiedImageError

from app.models.enums import MediaKind
from app.services.media import errors

MAX_IMAGE_BYTES = 15 * 1024 * 1024
MAX_PDF_BYTES = 50 * 1024 * 1024
# 60 MP is far above any phone camera the shop uses and far below a bomb.
MAX_IMAGE_PIXELS = 60_000_000

# Keep Pillow's own bomb guard aligned with the pipeline's explicit limit.
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS

SniffedType = Literal["jpeg", "png", "webp", "pdf"]
_IMAGE_TYPES: frozenset[str] = frozenset({"jpeg", "png", "webp"})

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def is_pdf_kind(kind: MediaKind | str) -> bool:
    return MediaKind(kind) is MediaKind.SUMMARY


def sniff_media_type(data: bytes) -> SniffedType | None:
    """Identify a supported type from its magic bytes alone."""
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(_PNG_SIGNATURE):
        return "png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data.startswith(b"%PDF-"):
        return "pdf"
    return None


def validate_upload(kind: MediaKind | str, data: bytes) -> SniffedType:
    """Fast submission-time gate: emptiness, size and magic bytes.

    Raises :class:`errors.MediaError` with the Arabic cause + next step. No
    bytes are written before this passes, so a rejected upload stores nothing.
    """
    media_kind = MediaKind(kind)
    if not data:
        raise errors.EMPTY_FILE

    limit = MAX_PDF_BYTES if media_kind is MediaKind.SUMMARY else MAX_IMAGE_BYTES
    if len(data) > limit:
        raise errors.PDF_TOO_LARGE if media_kind is MediaKind.SUMMARY else errors.IMAGE_TOO_LARGE

    sniffed = sniff_media_type(data)
    if sniffed is None:
        raise errors.UNSUPPORTED_TYPE
    if media_kind is MediaKind.SUMMARY and sniffed != "pdf":
        raise errors.UNSUPPORTED_TYPE
    if media_kind is not MediaKind.SUMMARY and sniffed not in _IMAGE_TYPES:
        raise errors.UNSUPPORTED_TYPE
    return sniffed


def validate_image(data: bytes) -> None:
    """Deep image check: parse-verify, load and enforce the pixel budget."""
    try:
        with Image.open(BytesIO(data)) as probe:
            probe.verify()
        with Image.open(BytesIO(data)) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"}:
                raise errors.UNSUPPORTED_TYPE
            image.load()
            if image.width <= 0 or image.height <= 0:
                raise errors.CORRUPT_IMAGE
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise errors.IMAGE_TOO_MANY_PIXELS
    except errors.MediaError:
        raise
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError) as exc:
        raise errors.CORRUPT_IMAGE from exc


def validate_pdf(data: bytes) -> None:
    """Deep PDF check: parse-verify, reject encryption, require a page."""
    try:
        with pikepdf.open(BytesIO(data)) as pdf:
            if len(pdf.pages) == 0:
                raise errors.EMPTY_PDF
            # Touch the box so a structurally broken page is caught here.
            for page in pdf.pages:
                _ = page.MediaBox
    except errors.MediaError:
        raise
    except pikepdf.PasswordError as exc:
        raise errors.ENCRYPTED_PDF from exc
    except (pikepdf.PdfError, ValueError, OSError, RuntimeError) as exc:
        raise errors.CORRUPT_PDF from exc
