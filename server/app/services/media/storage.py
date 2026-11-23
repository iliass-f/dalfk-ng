"""The only writer of the served media volume (DR-1, Story 1.3).

Every path the pipeline stores is content-hash versioned:

    /media/books/{book_id}/cover-front.{hash}.webp
    /media/books/{book_id}/cover-front.{hash}.w360.webp
    /media/books/{book_id}/cover-back.{hash}.jpg
    /media/books/{book_id}/summary.{hash}.pdf
    /media/authors/{author_id}/photo.{hash}.webp   (Story 1.14)
    /media/brand/{key}.{hash}.webp                 (Story 1.17)

The hash is the cache-buster — never a query string — so a new asset gets a new
immutable URL and Caddy can cache it forever. Writes are atomic (temp file in
the same directory, then ``os.replace``), which makes a retried job safe: the
same input produces the same hash and overwrites identical bytes.

Staged uploads live **outside** ``media_root`` (``ingest_staging_root``); an
unwatermarked byte never sits in the publicly served tree.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import re
import uuid
from pathlib import Path

from app.models.enums import MediaKind

HASH_LENGTH = 16
_HASH_RE = re.compile(r"^[0-9a-f]{16}$")
_BOOK_DIR_RE = re.compile(r"^books/\d+$")
_AUTHOR_DIR_RE = re.compile(r"^authors/\d+$")
# A site-asset key is code-owned: lowercase, digits and dashes only.
_ASSET_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,59}$")

KIND_SLUGS: dict[MediaKind, str] = {
    MediaKind.COVER_FRONT: "cover-front",
    MediaKind.COVER_BACK: "cover-back",
    MediaKind.SUMMARY: "summary",
    MediaKind.AUTHOR_PHOTO: "photo",
    MediaKind.BRAND_PHOTO: "brand-photo",
}

KIND_EXTENSIONS: dict[MediaKind, str] = {
    MediaKind.COVER_FRONT: "webp",
    MediaKind.COVER_BACK: "webp",
    MediaKind.SUMMARY: "pdf",
    MediaKind.AUTHOR_PHOTO: "webp",
    MediaKind.BRAND_PHOTO: "webp",
}


def content_hash(*parts: bytes) -> str:
    """A short, stable cache-buster derived from the stored bytes."""
    digest = hashlib.sha256()
    for part in parts:
        digest.update(part)
    return digest.hexdigest()[:HASH_LENGTH]


def kind_slug(kind: MediaKind | str) -> str:
    return KIND_SLUGS[MediaKind(kind)]


def relative_asset_path(
    book_id: int,
    kind: MediaKind | str,
    hash_value: str,
    *,
    width: int | None = None,
    extension: str | None = None,
) -> str:
    """Build a validated relative media path (never user input)."""
    if not isinstance(book_id, int) or isinstance(book_id, bool) or book_id <= 0:
        raise ValueError("book_id must be a positive integer")
    if not _HASH_RE.fullmatch(hash_value):
        raise ValueError("hash must be 16 lowercase hex characters")

    media_kind = MediaKind(kind)
    if media_kind is MediaKind.AUTHOR_PHOTO:
        raise ValueError("author photos use relative_author_asset_path")
    if media_kind is MediaKind.BRAND_PHOTO:
        raise ValueError("brand photos use relative_brand_asset_path")
    suffix = extension or KIND_EXTENSIONS[media_kind]
    base = f"books/{book_id}/{KIND_SLUGS[media_kind]}.{hash_value}"
    if width is None:
        return f"{base}.{suffix}"
    if width <= 0:
        raise ValueError("width must be positive")
    return f"{base}.w{width}.{suffix}"


def relative_author_asset_path(
    author_id: int,
    hash_value: str,
    *,
    width: int | None = None,
    extension: str | None = None,
) -> str:
    """Build a validated author-portrait path (Story 1.14).

    An author portrait is not an edition asset, so it lives under
    ``authors/{id}/photo.{hash}`` rather than the ``books/`` tree. It is still
    part of the one pipeline and the one media volume.
    """
    if (
        not isinstance(author_id, int)
        or isinstance(author_id, bool)
        or author_id <= 0
    ):
        raise ValueError("author_id must be a positive integer")
    if not _HASH_RE.fullmatch(hash_value):
        raise ValueError("hash must be 16 lowercase hex characters")
    suffix = extension or KIND_EXTENSIONS[MediaKind.AUTHOR_PHOTO]
    base = f"authors/{author_id}/{KIND_SLUGS[MediaKind.AUTHOR_PHOTO]}.{hash_value}"
    if width is None:
        return f"{base}.{suffix}"
    if width <= 0:
        raise ValueError("width must be positive")
    return f"{base}.w{width}.{suffix}"


def relative_brand_asset_path(
    asset_key: str,
    hash_value: str,
    *,
    width: int | None = None,
    extension: str | None = None,
) -> str:
    """Build a validated site-brand asset path (Story 1.17).

    A brand photo belongs to the site, not to an edition or an author, so it
    lives under ``brand/{key}.{hash}``. It still enters the one pipeline and
    the one media volume — only the seal watermark is skipped by kind.
    """
    if not isinstance(asset_key, str) or not _ASSET_KEY_RE.fullmatch(asset_key):
        raise ValueError("asset key must be lowercase letters, digits and dashes")
    if not _HASH_RE.fullmatch(hash_value):
        raise ValueError("hash must be 16 lowercase hex characters")
    suffix = extension or KIND_EXTENSIONS[MediaKind.BRAND_PHOTO]
    base = f"brand/{asset_key}.{hash_value}"
    if width is None:
        return f"{base}.{suffix}"
    if width <= 0:
        raise ValueError("width must be positive")
    return f"{base}.w{width}.{suffix}"


def variant_relative_path(relative_path: str, width: int) -> str:
    """Derive the ``.w{width}`` variant of a stored image path.

    The pipeline stores ``cover-front.{hash}.webp`` plus ``.w360`` / ``.w640``
    / ``.w1024`` siblings. Given the canonical path, this returns the sibling
    name without touching the filesystem — the listing API uses it to hand
    BookCards a card-sized cover. Non-image paths are returned unchanged so a
    caller can never fabricate a variant URL for a PDF.
    """
    if width <= 0:
        raise ValueError("width must be positive")
    relative = url_to_relative(relative_path)
    stem, dot, extension = relative.rpartition(".")
    if not dot or extension.lower() not in {"webp", "jpg", "jpeg", "png"}:
        return relative
    return f"{stem}.w{width}.{extension}"


def public_url(relative_path: str) -> str:
    """The URL stored on the edition and rendered by the public site."""
    return f"/media/{relative_path.lstrip('/')}"


def url_to_relative(url_or_path: str) -> str:
    """Accept ``/media/books/...`` or ``books/...`` and return the latter."""
    value = url_or_path.strip()
    if value.startswith("/media/"):
        value = value[len("/media/") :]
    return value.lstrip("/")


def absolute_path(media_root: Path | str, relative_path: str) -> Path:
    """Resolve a media-relative path, refusing traversal outside the root."""
    root = Path(media_root).resolve()
    relative = url_to_relative(relative_path)
    if not relative or relative.startswith("../") or "/../" in relative:
        raise ValueError("media path escapes the media root")
    candidate = (root / relative).resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("media path escapes the media root")
    return candidate


def atomic_write(media_root: Path | str, relative_path: str, data: bytes) -> Path:
    """Write one stored asset atomically inside the media volume."""
    destination = absolute_path(media_root, relative_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
    try:
        with temporary.open("wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination


def remove_if_present(path: Path | str | None) -> None:
    if path is None:
        return
    # Cleanup is best-effort; the stored artifact path is already gone.
    with contextlib.suppress(OSError):
        Path(path).unlink(missing_ok=True)


def stage_upload(staging_root: Path | str, data: bytes, *, suffix: str) -> Path:
    """Persist an accepted upload outside the served tree for the runner."""
    if not re.fullmatch(r"[a-z0-9]{2,5}", suffix):
        raise ValueError("invalid staging suffix")
    root = Path(staging_root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{uuid.uuid4().hex}.{suffix}"
    with path.open("xb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    return path


def book_directory(relative_path: str) -> str | None:
    """Return ``books/{id}`` for a stored asset path (used by the audit)."""
    match = _BOOK_DIR_RE.match(Path(url_to_relative(relative_path)).parent.as_posix())
    return match.group(0) if match else None
