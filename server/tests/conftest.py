import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

# Settings must validate before `app.main` is imported. These are test-only
# values; production configuration lives in the environment (see .env.example).
os.environ.setdefault("DALFK_ENVIRONMENT", "test")
os.environ.setdefault("DALFK_DATABASE_URL", "sqlite://")
os.environ.setdefault("DALFK_SECRET_KEY", "test-only-secret-key")
os.environ.setdefault("DALFK_OTEL_ENABLED", "false")


@pytest.fixture
def db_engine(tmp_path: Path) -> Iterator[Engine]:
    """A fresh file-backed SQLite database (WAL + FKs, like production)."""
    import app.models  # noqa: F401  (registers the metadata)
    from app.db import Base, create_db_engine

    engine = create_db_engine(f"sqlite:///{tmp_path / 'test.db'}")
    Base.metadata.create_all(engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db_session(db_engine: Engine) -> Iterator[Session]:
    factory = sessionmaker(bind=db_engine, expire_on_commit=False, autoflush=False)
    session = factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
