"""Image leg: metadata stripping, UX breakpoints, seal watermark, hash storage.

The assertions are deliberately physical — files on disk, reopened pixels,
re-detected seal — because the story's promise is about what the visitor
downloads, not about a return value.
"""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

import pytest
from app.services.media import errors, images, storage, watermark
from PIL import Image

from media_helpers import cover_image_bytes, media_settings

HASH_RE = re.compile(r"^[0-9a-f]{16}$")


def test_image_ingest_stores_webp_and_jpeg_variants_hash_versioned(tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    result = images.process_image(
        cover_image_bytes(1600, 2400),
        book_id=12,
        kind="cover_front",
        media_root=settings.media_root,
    )

    assert HASH_RE.fullmatch(result.hash)
    assert result.primary_relative_path == f"books/12/cover-front.{result.hash}.webp"
    assert result.primary_url == f"/media/{result.primary_relative_path}"
    assert "?" not in result.primary_url
    assert result.watermark_verified is True

    formats = {(variant.width, variant.format) for variant in result.variants}
    assert (360, "webp") in formats
    assert (640, "webp") in formats
    assert (1024, "webp") in formats
    assert (1200, "jpeg") in formats

    # The largest served webp is the 1024 breakpoint, never the camera size.
    assert result.width == 1024
    for variant in result.variants:
        stored = settings.media_root / variant.relative_path
        assert stored.is_file(), variant.relative_path
        assert stored.stat().st_size == variant.bytes


def test_stored_image_carries_the_seal_and_original_does_not(tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    original = cover_image_bytes(1200, 1800)
    result = images.process_image(
        original, book_id=3, kind="cover_back", media_root=settings.media_root
    )

    stored = settings.media_root / result.primary_relative_path
    with Image.open(stored) as reopened:
        assert reopened.mode == "RGB"
        assert watermark.image_watermark_present(reopened) is True
        placement = watermark.seal_placement(reopened.width, reopened.height)
        # The seal sits in the start (bottom-right) corner, not in the middle.
        assert placement.x > reopened.width / 2
        assert placement.y > reopened.height / 2

    with Image.open(BytesIO(original)) as clean:
        assert watermark.image_watermark_present(clean) is False


def test_metadata_is_stripped_from_the_stored_cover(tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    source = cover_image_bytes(1200, 1800, with_exif=True)
    result = images.process_image(
        source, book_id=8, kind="cover_front", media_root=settings.media_root
    )

    with Image.open(BytesIO(source)) as original:
        assert original.getexif(), "fixture must carry EXIF for this test to mean anything"

    with Image.open(settings.media_root / result.primary_relative_path) as stored:
        assert not stored.getexif()
        for key in ("exif", "icc_profile", "xmp"):
            assert key not in stored.info, key


def test_small_source_is_never_upscaled(tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    result = images.process_image(
        cover_image_bytes(300, 450), book_id=5, kind="cover_front", media_root=settings.media_root
    )
    assert result.width == 300
    assert {variant.width for variant in result.variants} == {300}


def test_watermark_failure_stores_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = media_settings(tmp_path)
    monkeypatch.setattr(
        watermark, "apply_image_watermark", lambda image: image.convert("RGB")
    )

    with pytest.raises(errors.MediaError) as exc_info:
        images.process_image(
            cover_image_bytes(), book_id=9, kind="cover_front", media_root=settings.media_root
        )

    assert exc_info.value.code == "watermark_missing"
    stored_files = list(settings.media_root.rglob("*")) if settings.media_root.exists() else []
    assert [path for path in stored_files if path.is_file()] == []


def test_reingest_is_idempotent_and_hash_is_the_cache_buster(tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    data = cover_image_bytes(900, 1350)
    first = images.process_image(
        data, book_id=2, kind="cover_front", media_root=settings.media_root
    )
    files_after_first = {
        path.relative_to(settings.media_root).as_posix()
        for path in settings.media_root.rglob("*")
        if path.is_file()
    }
    second = images.process_image(
        data, book_id=2, kind="cover_front", media_root=settings.media_root
    )

    assert second.hash == first.hash
    assert second.primary_relative_path == first.primary_relative_path
    files_after_second = {
        path.relative_to(settings.media_root).as_posix()
        for path in settings.media_root.rglob("*")
        if path.is_file()
    }
    assert files_after_second == files_after_first


def test_transparent_png_is_composited_on_paper_not_black(tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    transparent = Image.new("RGBA", (400, 600), (0, 0, 0, 0))
    buffer = BytesIO()
    transparent.save(buffer, format="PNG")

    result = images.process_image(
        buffer.getvalue(), book_id=11, kind="cover_front", media_root=settings.media_root
    )
    with Image.open(settings.media_root / result.primary_relative_path) as stored:
        assert stored.getpixel((5, 5)) == (255, 255, 255)


def test_storage_refuses_path_traversal(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        storage.absolute_path(tmp_path / "media", "../secrets.txt")
    with pytest.raises(ValueError):
        storage.relative_asset_path(1, "cover_front", "../bad")
