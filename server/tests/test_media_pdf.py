"""PDF leg: every page stamped, linearized, hash-versioned, verified after save.

The marker assertion is per page on purpose: a stamp that lands only on page 1
is the exact failure the Filigrane Fortress cannot tolerate.
"""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

import pikepdf
import pytest
from app.services.media import errors, pdfs, storage

from media_helpers import media_settings, summary_pdf_bytes

HASH_RE = re.compile(r"^[0-9a-f]{16}$")


def _content(page: pikepdf.Page) -> bytes:
    return pdfs._page_content(page)


def test_every_page_carries_the_watermark_and_the_file_is_linearized(tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    source = summary_pdf_bytes(pages=4)

    with pikepdf.open(BytesIO(source)) as original:
        assert len(original.pages) == 4
        assert all(pdfs.MARKER not in _content(page) for page in original.pages)

    result = pdfs.process_pdf(source, book_id=21, media_root=settings.media_root)

    assert HASH_RE.fullmatch(result.hash)
    assert result.primary_relative_path == f"books/21/summary.{result.hash}.pdf"
    assert result.primary_url == f"/media/{result.primary_relative_path}"
    assert result.page_count == 4
    assert result.watermark_verified is True
    assert result.ghostscript_applied is False  # no binary in the test env
    assert result.ghostscript_note in {"ghostscript_missing", None}

    stored = settings.media_root / result.primary_relative_path
    assert stored.is_file()
    with pikepdf.open(stored) as served:
        assert served.is_linearized is True
        assert len(served.pages) == 4
        for page in served.pages:
            assert pdfs.MARKER in _content(page)
            # The visible seal lives in the overlay XObject on the page.
            assert "/XObject" in str(page.Resources)


def test_unwatermarked_pdf_is_never_stored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = media_settings(tmp_path)
    monkeypatch.setattr(pdfs, "stamp_watermark", lambda data: data)

    with pytest.raises(errors.MediaError) as exc_info:
        pdfs.process_pdf(summary_pdf_bytes(), book_id=2, media_root=settings.media_root)

    assert exc_info.value.code == "watermark_missing"
    if settings.media_root.exists():
        assert [path for path in settings.media_root.rglob("*") if path.is_file()] == []


def test_pdf_reingest_is_idempotent(tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    data = summary_pdf_bytes(pages=2)
    first = pdfs.process_pdf(data, book_id=3, media_root=settings.media_root)
    second = pdfs.process_pdf(data, book_id=3, media_root=settings.media_root)

    assert second.hash == first.hash
    assert second.primary_relative_path == first.primary_relative_path
    assert sorted(path.name for path in settings.media_root.rglob("*") if path.is_file()) == [
        first.primary_relative_path.rsplit("/", 1)[1]
    ]


def test_ghostscript_missing_is_recorded_not_fatal(tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    result = pdfs.process_pdf(
        summary_pdf_bytes(pages=1),
        book_id=4,
        media_root=settings.media_root,
        ghostscript_binary="definitely-not-installed-gs",
    )
    assert result.ghostscript_applied is False
    assert result.ghostscript_note == "ghostscript_missing"
    assert result.watermark_verified is True


def test_pdf_watermark_presence_rejects_a_missing_marker(tmp_path: Path) -> None:
    assert pdfs.pdf_watermark_present(summary_pdf_bytes()) is False
    assert pdfs.pdf_watermark_present(b"not a pdf at all") is False


def test_pdf_storage_path_is_hash_versioned_without_query_strings(tmp_path: Path) -> None:
    settings = media_settings(tmp_path)
    result = pdfs.process_pdf(summary_pdf_bytes(), book_id=77, media_root=settings.media_root)
    assert result.primary_url.startswith("/media/books/77/summary.")
    assert "?" not in result.primary_url
    assert storage.absolute_path(settings.media_root, result.primary_url).is_file()
