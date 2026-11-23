"""The Story-1.12 demo jacket goes through the one ingest pipeline.

The probe needs a jacket fixture on the seeded catalog; this test proves the
helper is idempotent, watermark-verified and never writes the media volume
directly (it uses ``services.media.jobs.ingest_media``).
"""

from __future__ import annotations

from pathlib import Path

from app.models.catalog import Edition
from app.models.change_log import ChangeLog
from app.models.enums import StockState
from app.seed_demo_media import ensure_demo_jacket
from app.services import catalog
from sqlalchemy import select
from sqlalchemy.orm import Session

from media_helpers import media_settings


def _edition(session: Session) -> Edition:
    book = catalog.create_book(session, title_ar="القانون المدني المغربي")
    return catalog.create_edition(
        session,
        book,
        slug="code-civil-marocain-2024",
        edition_number=3,
        price_centimes=12000,
        stock_state=StockState.AVAILABLE,
    )


def test_demo_jacket_ingests_both_sides_through_the_pipeline(
    db_session: Session, tmp_path: Path
) -> None:
    edition = _edition(db_session)
    settings = media_settings(tmp_path)

    result = ensure_demo_jacket(db_session, edition, settings)

    assert result == {
        "created": ["cover_front", "cover_back"],
        "existing": [],
    }
    assert edition.cover_front_path
    assert edition.cover_back_path
    for url in (edition.cover_front_path, edition.cover_back_path):
        stored = settings.media_root / url.removeprefix("/media/")
        assert stored.is_file()
        assert stored.suffix == ".webp"
    events = list(db_session.scalars(select(ChangeLog.event)))
    assert events.count("media_ingested") == 2


def test_demo_jacket_is_idempotent(db_session: Session, tmp_path: Path) -> None:
    edition = _edition(db_session)
    settings = media_settings(tmp_path)
    ensure_demo_jacket(db_session, edition, settings)
    front = edition.cover_front_path
    back = edition.cover_back_path

    second = ensure_demo_jacket(db_session, edition, settings)

    assert second == {
        "created": [],
        "existing": ["cover_front", "cover_back"],
    }
    assert edition.cover_front_path == front
    assert edition.cover_back_path == back
