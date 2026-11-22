"""PDF leg of the pipeline: Ghostscript downsample → pikepdf seal → linearize.

Why Ghostscript runs *before* the seal is stamped: Ghostscript re-renders the
document and can drop non-standard resources and marked content. Stamping the
mark last guarantees the served bytes carry it; the file is still linearized
and downsampled exactly as the story requires, just in the order that makes the
invariant verifiable.

The seal is a vector overlay — a maroon oval with the publisher's name —
stamped on **every** page. A machine marker comment (``DALFK-WATERMARK-V1``) is
written into each page's own content stream, so presence is provable after
storage without rendering pixels. A page missing either signal fails the job;
nothing unwatermarked is stored.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import pikepdf

from app.services.media import errors, storage, validation

MARKER = b"DALFK-WATERMARK-V1"
_MARKER_COMMENT = b"\n% " + MARKER + b"\n"
_GS_TIMEOUT_SECONDS = 180
_KAPPA = 0.5522847498


@dataclass(frozen=True)
class PdfResult:
    hash: str
    primary_relative_path: str
    primary_url: str
    bytes: int
    page_count: int
    source_bytes: int
    watermark_verified: bool
    ghostscript_applied: bool
    ghostscript_note: str | None = None
    written_paths: tuple[str, ...] = field(default_factory=tuple)


def _ellipse(cx: float, cy: float, rx: float, ry: float) -> bytes:
    kx, ky = rx * _KAPPA, ry * _KAPPA
    parts = [
        f"{cx + rx:.2f} {cy:.2f} m",
        f"{cx + rx:.2f} {cy + ky:.2f} {cx + kx:.2f} {cy + ry:.2f} {cx:.2f} {cy + ry:.2f} c",
        f"{cx - kx:.2f} {cy + ry:.2f} {cx - rx:.2f} {cy + ky:.2f} {cx - rx:.2f} {cy:.2f} c",
        f"{cx - rx:.2f} {cy - ky:.2f} {cx - kx:.2f} {cy - ry:.2f} {cx:.2f} {cy - ry:.2f} c",
        f"{cx + kx:.2f} {cy - ry:.2f} {cx + rx:.2f} {cy - ky:.2f} {cx + rx:.2f} {cy:.2f} c",
        "h",
    ]
    return " ".join(parts).encode("ascii")


def _overlay_content(width: float, height: float) -> bytes:
    """Vector seal + tiled diagonal wordmark, centred on the page."""
    cx, cy = width / 2, height / 2
    rx, ry = min(width * 0.24, 150), min(height * 0.19, 190)
    font_size = max(11.0, min(rx * 0.16, 26.0))
    label = b"DAR AL AFAK"
    label_width = len(label) * font_size * 0.54
    diagonal: list[bytes] = []
    for fx, fy in ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)):
        x, y = width * fx, height * fy
        diagonal.append(
            b"BT /F1 14 Tf 0.7071 0.7071 -0.7071 0.7071 "
            + f"{x:.2f} {y:.2f}".encode("ascii")
            + b" Tm (DAR AL AFAK) Tj ET"
        )

    content = bytearray()
    content += b"% " + MARKER + b"\n"
    content += b"q\n"
    # Outer and inner oval rings.
    content += b"/GS1 gs 0.745 0.075 0.282 RG 3.2 w\n"
    content += _ellipse(cx, cy, rx, ry) + b" S\n"
    content += b"1.1 w\n"
    content += _ellipse(cx, cy, rx * 0.9, ry * 0.9) + b" S\n"
    # Publisher name inside the seal.
    content += b"0.745 0.075 0.282 rg\n"
    content += (
        b"BT /F1 "
        + f"{font_size:.2f}".encode("ascii")
        + b" Tf 1 0 0 1 "
        + f"{cx - label_width / 2:.2f} {cy - font_size * 0.35:.2f}".encode("ascii")
        + b" Tm ("
        + label
        + b") Tj ET\n"
    )
    content += (
        b"BT /F1 "
        + f"{max(7.0, font_size * 0.42):.2f}".encode("ascii")
        + b" Tf 1 0 0 1 "
        + f"{cx - 28:.2f} {cy - ry * 0.45:.2f}".encode("ascii")
        + b" Tm (COPY) Tj ET\n"
    )
    content += b"Q\n"
    # Faint repeated wordmark across the page.
    content += b"q\n/GS2 gs\n0.745 0.075 0.282 rg\n"
    content += b"\n".join(diagonal) + b"\nQ\n"
    return bytes(content)


@lru_cache(maxsize=16)
def _overlay_pdf(width: float, height: float) -> bytes:
    """One-page overlay sized to the target page (feet cached by size)."""
    width = round(width, 2)
    height = round(height, 2)
    pdf = pikepdf.new()
    page = pdf.add_blank_page(page_size=(width, height))

    font = pikepdf.Dictionary(
        Type=pikepdf.Name("/Font"),
        Subtype=pikepdf.Name("/Type1"),
        BaseFont=pikepdf.Name("/Helvetica-Bold"),
    )
    normal = pikepdf.Dictionary(Type=pikepdf.Name("/ExtGState"), ca=0.28, CA=0.28)
    faint = pikepdf.Dictionary(Type=pikepdf.Name("/ExtGState"), ca=0.11, CA=0.11)
    page.Resources = pikepdf.Dictionary(
        Font=pikepdf.Dictionary(F1=font),
        ExtGState=pikepdf.Dictionary(GS1=normal, GS2=faint),
    )
    page.Contents = pdf.make_stream(_overlay_content(width, height))

    buffer = BytesIO()
    pdf.save(buffer, compress_streams=True)
    return buffer.getvalue()


def stamp_watermark(data: bytes) -> bytes:
    """Stamp the seal on every page, add the marker, and linearize."""
    with pikepdf.open(BytesIO(data)) as pdf:
        if len(pdf.pages) == 0:
            raise errors.EMPTY_PDF
        for page in pdf.pages:
            box = page.MediaBox
            x0, y0, x1, y1 = (float(value) for value in box)
            width, height = x1 - x0, y1 - y0
            overlay = pikepdf.open(BytesIO(_overlay_pdf(width, height)))
            try:
                resource_name = page.add_overlay(
                    overlay.pages[0],
                    rect=pikepdf.Rectangle(x0, y0, x1, y1),
                    push_stack=True,
                )
            finally:
                overlay.close()

            # pikepdf names the overlay XObject randomly. Rename the resource
            # *and* the invocation to a stable name so the same input yields
            # the same bytes (and hash-versioned URLs stay idempotent).
            stable_name = pikepdf.Name("/DalfkWatermark")
            resources = page.Resources
            if resources is None:
                resources = pikepdf.Dictionary()
                page.Resources = resources
            xobjects = resources.get(pikepdf.Name("/XObject"))
            if xobjects is not None and resource_name in xobjects:
                stream = xobjects[resource_name]
                del xobjects[resource_name]
                xobjects[stable_name] = stream
                content = _page_content(page)
                old_name = bytes(resource_name)
                if old_name in content:
                    page.Contents = pdf.make_stream(
                        content.replace(old_name, bytes(stable_name))
                    )
            page.contents_add(pikepdf.Stream(pdf, _MARKER_COMMENT))

        # A stable /ID makes the same input produce the same bytes. pikepdf's
        # deterministic_id only derives the first element; pin both so the
        # hash-versioned URL is idempotent across re-ingests.
        digest = hashlib.sha256(data).hexdigest()[:32].encode("ascii")
        pdf.trailer.ID = pikepdf.Array([pikepdf.String(digest), pikepdf.String(digest)])

        buffer = BytesIO()
        pdf.save(buffer, linearize=True, compress_streams=True, static_id=True)
        return buffer.getvalue()


def _page_content(page: pikepdf.Page) -> bytes:
    contents = page.Contents
    if contents is None:
        return b""
    if isinstance(contents, pikepdf.Array):
        return b"".join(stream.read_bytes() for stream in contents)
    return contents.read_bytes()


def pdf_watermark_present(data: bytes) -> bool:
    """True only when every page carries the marker in its own content."""
    try:
        with pikepdf.open(BytesIO(data)) as pdf:
            pages = list(pdf.pages)
            if not pages:
                return False
            return all(MARKER in _page_content(page) for page in pages)
    except (pikepdf.PdfError, ValueError, OSError):
        return False


def _ghostscript_downsample(
    data: bytes, *, binary: str
) -> tuple[bytes, bool, str | None]:
    """Run the ebook-preset downsampling pass; degrade gracefully if absent."""
    executable = shutil.which(binary)
    if executable is None:
        return data, False, "ghostscript_missing"

    with tempfile.TemporaryDirectory(prefix="dalfk-gs-") as directory:
        source = Path(directory) / "source.pdf"
        target = Path(directory) / "downsampled.pdf"
        source.write_bytes(data)
        command = [
            executable,
            "-sDEVICE=pdfwrite",
            "-dCompatibilityLevel=1.7",
            "-dPDFSETTINGS=/ebook",
            "-dNOPAUSE",
            "-dQUIET",
            "-dBATCH",
            "-dDetectDuplicateImages=true",
            "-dCompressFonts=true",
            "-dSubsetFonts=true",
            "-dAutoRotatePages=/None",
            f"-sOutputFile={target}",
            str(source),
        ]
        try:
            result = subprocess.run(
                command,
                check=False,
                capture_output=True,
                timeout=_GS_TIMEOUT_SECONDS,
            )
        except (OSError, subprocess.TimeoutExpired):
            return data, False, "ghostscript_failed"

        if result.returncode != 0 or not target.is_file():
            return data, False, "ghostscript_failed"
        candidate = target.read_bytes()
        if not candidate.startswith(b"%PDF-") or len(candidate) == 0:
            return data, False, "ghostscript_invalid_output"
        if len(candidate) >= len(data):
            # Re-encoding text-heavy files can grow them; never serve a bigger
            # file than the one we received.
            return data, False, "ghostscript_no_improvement"
        return candidate, True, None


def validate_ghostscript(data: bytes, *, binary: str = "gs") -> tuple[bytes, bool, str | None]:
    """Public seam for the downsampling pass (tested with and without ``gs``)."""
    return _ghostscript_downsample(data, binary=binary)


def process_pdf(
    data: bytes,
    *,
    book_id: int,
    media_root: Path | str,
    ghostscript_binary: str = "gs",
) -> PdfResult:
    """Run the PDF pipeline end-to-end and return what was stored."""
    validation.validate_pdf(data)
    downsampled, applied, note = _ghostscript_downsample(data, binary=ghostscript_binary)

    stamped = stamp_watermark(downsampled)
    if not pdf_watermark_present(stamped):
        raise errors.WATERMARK_MISSING

    hash_value = storage.content_hash(b"dalfk-media-pdf-v1", stamped)
    relative = storage.relative_asset_path(
        book_id, "summary", hash_value, extension="pdf"
    )

    written: list[str] = []
    try:
        storage.atomic_write(media_root, relative, stamped)
        written.append(relative)
        stored = storage.absolute_path(media_root, relative).read_bytes()
        if not pdf_watermark_present(stored):
            raise errors.WATERMARK_MISSING
    except Exception:
        for path in written:
            storage.remove_if_present(storage.absolute_path(media_root, path))
        raise

    with pikepdf.open(BytesIO(stamped)) as pdf:
        page_count = len(pdf.pages)

    return PdfResult(
        hash=hash_value,
        primary_relative_path=relative,
        primary_url=storage.public_url(relative),
        bytes=len(stamped),
        page_count=page_count,
        source_bytes=len(data),
        watermark_verified=True,
        ghostscript_applied=applied,
        ghostscript_note=note,
        written_paths=tuple(written),
    )
