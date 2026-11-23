"""Image leg of the pipeline: clean, resize, watermark, store WebP + JPEG.

Order is deliberate: EXIF transpose first (so phone captures are upright),
metadata is dropped by rebuilding the pixel buffer (no EXIF/XMP/ICC survives),
then each UX breakpoint gets its own resized, watermarked copy. WebP is the
served format; the JPEG variant exists for WhatsApp's unfurl (Story 1.8), which
is why the OG shot is rendered at 1200px.

The stored paths are hash-versioned by the primary WebP bytes, so a re-upload
of the same cover is idempotent and a changed cover gets a fresh URL.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

from app.models.enums import MediaKind
from app.services.media import errors, storage, validation, watermark

# The UX breakpoints that matter for a cover: 360 (reference phone), 640
# (tablet 3-up), 1024 (desktop 4-up / two-column book page).
UX_BREAKPOINT_WIDTHS: tuple[int, ...] = (360, 640, 1024)
OG_WIDTH = 1200
WEBP_QUALITY = 84
JPEG_QUALITY = 86


@dataclass(frozen=True)
class ImageVariant:
    width: int
    format: str
    relative_path: str
    url: str
    bytes: int


@dataclass(frozen=True)
class ImageResult:
    hash: str
    primary_relative_path: str
    primary_url: str
    bytes: int
    width: int
    height: int
    variants: tuple[ImageVariant, ...]
    watermark_verified: bool
    verified: bool
    written_paths: tuple[str, ...] = field(default_factory=tuple)


def clean_image(data: bytes) -> Image.Image:
    """Decode once into a metadata-free RGB canvas with white paper backing."""
    validation.validate_image(data)
    with Image.open(BytesIO(data)) as opened:
        # An animated WebP is still a cover: the first frame is the cover.
        try:
            opened.seek(0)
        except EOFError as exc:  # pragma: no cover - Pillow edge case
            raise errors.CORRUPT_IMAGE from exc
        upright = ImageOps.exif_transpose(opened)

        if upright.mode in {"RGBA", "LA", "P"}:
            rgba = upright.convert("RGBA")
            clean = Image.new("RGB", rgba.size, (255, 255, 255))
            clean.paste(rgba, mask=rgba.getchannel("A"))
            return clean
        return upright.convert("RGB")


def _variant_widths(original_width: int) -> list[int]:
    """The UX breakpoints capped by the original; never upscale.

    A photo larger than 1024 is not served at its camera resolution — the
    largest served variant is the 1024 breakpoint. A small source keeps its own
    width (up to the next breakpoint) so a 500px scan is not blown up to 640.
    """
    widths = {min(width, original_width) for width in UX_BREAKPOINT_WIDTHS}
    if original_width < UX_BREAKPOINT_WIDTHS[0]:
        widths.add(original_width)
    return sorted(width for width in widths if width > 0)


def _encode_webp(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="WEBP", quality=WEBP_QUALITY, method=4)
    return buffer.getvalue()


def _encode_jpeg(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
    return buffer.getvalue()


def process_image(
    data: bytes,
    *,
    book_id: int | None = None,
    author_id: int | None = None,
    asset_key: str | None = None,
    kind: MediaKind | str,
    media_root: Path | str,
    apply_watermark: bool = True,
) -> ImageResult:
    """Run the image pipeline end-to-end and return what was stored.

    Covers carry the seal; author portraits (Story 1.14) and site brand photos
    (Story 1.17) are the deliberate exceptions. They still pass through
    validation, metadata stripping, the same resize breakpoints and the one
    storage writer — only the watermark stage is skipped by kind. The stored
    file is reopened and verified either way.
    """
    media_kind = MediaKind(kind)
    if media_kind is MediaKind.SUMMARY:
        raise ValueError("summary assets are PDFs and never enter the image pipeline")

    if media_kind is MediaKind.BRAND_PHOTO:
        if asset_key is None:
            raise ValueError("brand photos require an asset_key")
        # A brand photo is not a published scan: no seal, same as a portrait.
        stamp = False

        def path_for(
            hash_value: str, *, width: int | None = None, extension: str
        ) -> str:
            return storage.relative_brand_asset_path(
                asset_key, hash_value, width=width, extension=extension
            )

    elif media_kind is MediaKind.AUTHOR_PHOTO:
        if author_id is None:
            raise ValueError("author photos require an author_id")
        # A portrait is never a published scan; do not let a caller re-enable
        # the seal by kind. This is the one pipeline with one explicit skip.
        stamp = False

        def path_for(
            hash_value: str, *, width: int | None = None, extension: str
        ) -> str:
            return storage.relative_author_asset_path(
                author_id, hash_value, width=width, extension=extension
            )

    else:
        if book_id is None:
            raise ValueError("edition assets require a book_id")
        stamp = apply_watermark

        def path_for(
            hash_value: str, *, width: int | None = None, extension: str
        ) -> str:
            return storage.relative_asset_path(
                book_id, media_kind, hash_value, width=width, extension=extension
            )

    clean = clean_image(data)
    widths = _variant_widths(clean.width)

    def finish(image: Image.Image) -> Image.Image:
        return watermark.apply_image_watermark(image) if stamp else image

    encoded_webp: dict[int, bytes] = {}
    encoded_jpeg: dict[int, bytes] = {}
    for width in widths:
        if width == clean.width:
            variant_image = clean
        else:
            height = max(1, round(clean.height * width / clean.width))
            variant_image = clean.resize((width, height), Image.Resampling.LANCZOS)
        variant_image = finish(variant_image)
        encoded_webp[width] = _encode_webp(variant_image)
        encoded_jpeg[width] = _encode_jpeg(variant_image)

    primary_width = max(widths)
    primary_bytes = encoded_webp[primary_width]
    hash_value = storage.content_hash(b"dalfk-media-image-v1", primary_bytes)

    # The primary keeps the literal epic path (no width token); smaller
    # breakpoints carry `.w{width}`. The JPEG is the WhatsApp/OG variant.
    primary_relative = path_for(hash_value, extension="webp")
    og_width = min(OG_WIDTH, clean.width)
    if og_width not in encoded_jpeg:
        if og_width == clean.width:
            og_image = clean
        else:
            og_height = max(1, round(clean.height * og_width / clean.width))
            og_image = clean.resize((og_width, og_height), Image.Resampling.LANCZOS)
        encoded_jpeg[og_width] = _encode_jpeg(finish(og_image))
    og_jpeg_relative = path_for(hash_value, extension="jpg")

    planned: list[tuple[str, bytes, int, str]] = [
        (primary_relative, primary_bytes, primary_width, "webp"),
        (og_jpeg_relative, encoded_jpeg[og_width], og_width, "jpeg"),
    ]
    for width in widths:
        if width == primary_width:
            continue
        relative = path_for(hash_value, width=width, extension="webp")
        planned.append((relative, encoded_webp[width], width, "webp"))
        jpeg_relative = path_for(hash_value, width=width, extension="jpg")
        planned.append((jpeg_relative, encoded_jpeg[width], width, "jpeg"))

    written: list[str] = []
    try:
        for relative, payload, _width, _format in planned:
            storage.atomic_write(media_root, relative, payload)
            written.append(relative)

        verification_path = storage.absolute_path(media_root, primary_relative)
        with Image.open(verification_path) as stored:
            if stamp:
                verified = watermark.image_watermark_present(stored)
            else:
                stored.load()
                verified = stored.width == primary_width and stored.height > 0
        if not verified:
            raise errors.WATERMARK_MISSING if stamp else errors.CORRUPT_IMAGE
    except Exception:
        for relative in written:
            storage.remove_if_present(storage.absolute_path(media_root, relative))
        raise

    variants = tuple(
        ImageVariant(
            width=width,
            format=image_format,
            relative_path=relative,
            url=storage.public_url(relative),
            bytes=len(payload),
        )
        for relative, payload, width, image_format in planned
    )

    return ImageResult(
        hash=hash_value,
        primary_relative_path=primary_relative,
        primary_url=storage.public_url(primary_relative),
        bytes=len(primary_bytes),
        width=primary_width,
        height=max(1, round(clean.height * primary_width / clean.width)),
        variants=variants,
        watermark_verified=verified if stamp else False,
        verified=verified,
        written_paths=tuple(written),
    )
