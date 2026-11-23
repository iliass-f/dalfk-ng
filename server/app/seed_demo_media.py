"""Repeatable demo jacket for the real-stack hydration probe (Story 1.12).

The Story-1.2 seed is deliberately media-free (the pipeline's tests generate
their own bytes), but the Story-1.12 probe must open the JacketPairViewer
through real Caddy. This module generates a front/back cover for one seeded,
published edition **through the one ingest pipeline** — validate → watermark →
hash-versioned store — exactly like a staff upload or the legacy migration.

Run after ``app.seed``::

    uv run --directory server python -m app.seed_demo_media

It is idempotent: existing assets are left untouched.
"""

from __future__ import annotations

import argparse
from io import BytesIO

from PIL import Image, ImageDraw
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import session_scope
from app.models.catalog import Edition
from app.models.enums import MediaKind
from app.services.media.jobs import ingest_media

DEFAULT_SLUG = "code-civil-marocain-2024"

# Front/back are told apart by the pipeline's watermark and the probe's alt
# text (kind), so a plain two-tone demo image is enough — no Arabic glyph
# rendering dependency in this fixture.
_FRONT_COLOUR = (190, 19, 72)
_BACK_COLOUR = (247, 243, 238)


def _demo_image(colour: tuple[int, int, int]) -> bytes:
    image = Image.new("RGB", (1200, 1800), colour)
    draw = ImageDraw.Draw(image)
    draw.rectangle((80, 80, 1120, 1720), outline=(255, 255, 255), width=8)
    draw.rectangle((80, 1500, 1120, 1720), fill=(0, 0, 0))
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=88)
    return buffer.getvalue()


def ensure_demo_jacket(
    session: Session,
    edition: Edition,
    settings: Settings | None = None,
) -> dict[str, list[str]]:
    """Ingest whichever jacket sides this edition is missing.

    Returns ``{"created": [...], "existing": [...]}``. Going through
    ``ingest_media`` keeps DR-1 intact: there is no direct media-volume write
    anywhere in this helper.
    """
    settings = settings or get_settings()
    created: list[str] = []
    existing: list[str] = []

    assets = (
        (MediaKind.COVER_FRONT, "cover_front_path", "demo-front.jpg", _FRONT_COLOUR),
        (MediaKind.COVER_BACK, "cover_back_path", "demo-back.jpg", _BACK_COLOUR),
    )
    for kind, column, filename, colour in assets:
        if getattr(edition, column):
            existing.append(kind.value)
            continue
        job = ingest_media(
            session,
            edition=edition,
            media_kind=kind,
            filename=filename,
            data=_demo_image(colour),
            settings=settings,
        )
        if job.status.value != "done":
            raise RuntimeError(
                f"demo {kind.value} ingest failed: {job.error_code} {job.error_message_ar}"
            )
        created.append(kind.value)

    session.commit()
    return {"created": created, "existing": existing}


def _resolve_edition(session: Session, slug: str) -> Edition:
    edition = session.scalar(select(Edition).where(Edition.slug == slug))
    if edition is None:
        raise SystemExit(
            f"edition «{slug}» not found — run `python -m app.seed` first"
        )
    if not edition.is_published:
        raise SystemExit(f"edition «{slug}» is not published; the probe needs a public page")
    return edition


def main() -> None:  # pragma: no cover - thin CLI wrapper
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--slug",
        default=DEFAULT_SLUG,
        help=f"seeded published edition slug (default: {DEFAULT_SLUG})",
    )
    args = parser.parse_args()

    with session_scope() as session:
        edition = _resolve_edition(session, args.slug)
        result = ensure_demo_jacket(session, edition)
        print(
            f"demo jacket for {edition.slug}: "
            f"created={result['created']} existing={result['existing']}"
        )


if __name__ == "__main__":
    main()
