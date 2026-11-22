"""Fixtures for the media pipeline tests (synthetic covers and summaries)."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pikepdf
from app.config import Settings
from PIL import Image, ImageDraw
from pydantic import SecretStr


def cover_image_bytes(
    width: int = 1200,
    height: int = 1800,
    *,
    background: tuple[int, int, int] = (245, 240, 230),
    with_exif: bool = False,
) -> bytes:
    """A plausible jacket: a border, a title block, and no real content."""
    image = Image.new("RGB", (width, height), background)
    draw = ImageDraw.Draw(image)
    draw.rectangle(
        (draw_inset(width), draw_inset(height), width - draw_inset(width), height - draw_inset(height)),
        outline=(16, 16, 16),
        width=max(2, width // 120),
    )
    draw.text((width // 3, height // 2), "LAW BOOK", fill=(16, 16, 16))
    buffer = BytesIO()
    if with_exif:
        exif = Image.Exif()
        exif[0x010F] = "Office Phone"  # Make
        exif[0x0110] = "Test Camera"  # Model
        exif[0x0131] = "Dalfk test harness"
        image.save(buffer, format="JPEG", exif=exif.tobytes(), quality=90)
    else:
        image.save(buffer, format="PNG")
    return buffer.getvalue()


def draw_inset(size: int) -> int:
    return max(20, size // 15)


def summary_pdf_bytes(pages: int = 3, *, title: str = "Summary") -> bytes:
    """A small, valid multi-page PDF (no Ghostscript needed to create)."""
    pdf = pikepdf.new()
    font = pikepdf.Dictionary(
        Type=pikepdf.Name("/Font"),
        Subtype=pikepdf.Name("/Type1"),
        BaseFont=pikepdf.Name("/Helvetica"),
    )
    for index in range(pages):
        page = pdf.add_blank_page(page_size=(595, 842))
        page.Resources = pikepdf.Dictionary(Font=pikepdf.Dictionary(F1=font))
        page.Contents = pdf.make_stream(
            f"BT /F1 20 Tf 72 760 Td ({title} page {index + 1}) Tj ET".encode()
        )
    buffer = BytesIO()
    pdf.save(buffer)
    return buffer.getvalue()


def media_settings(tmp_path: Path) -> Settings:
    return Settings(
        environment="test",
        database_url="sqlite://",
        secret_key=SecretStr("test-only-secret-key"),
        media_root=tmp_path / "media",
        ingest_staging_root=tmp_path / "ingest-staging",
        web_static_root=tmp_path / "web-static",
        admin_root=tmp_path / "admin",
        otel_enabled=False,
        media_worker_enabled=False,
        media_audit_enabled=False,
        media_process_pool=False,
    )
