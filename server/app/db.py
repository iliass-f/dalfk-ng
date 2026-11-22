"""Database engine, session factory and the one naming convention.

Every table, column, foreign key, index and constraint name is owned by this
module's :data:`NAMING_CONVENTION` (architecture law): plural ``snake_case``
tables, ``snake_case`` columns, ``<singular>_id`` foreign keys and
``ix_<table>_<column>`` indexes. Models never hand-name a constraint.

SQLite runs in WAL mode with a 5 s ``busy_timeout`` and foreign keys ON. The
FastAPI process is the only writer (one-writer discipline); readers never see
a half-written catalog.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import MetaData, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import Settings, get_settings

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class AppendOnly:
    """Marker base for append-only tables.

    The listener below rejects ORM updates and deletes for every model that
    inherits this class. The change log and the analytics substrate are
    history, not state: a mutation is always a new row.
    """


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


@event.listens_for(Session, "before_flush")
def _reject_append_only_mutations(
    session: Session, _flush_context: object, _instances: object
) -> None:
    for obj in session.dirty:
        if isinstance(obj, AppendOnly):
            raise RuntimeError(
                f"{type(obj).__name__} is append-only: update it by appending a new row"
            )
    for obj in session.deleted:
        if isinstance(obj, AppendOnly):
            raise RuntimeError(
                f"{type(obj).__name__} is append-only: rows are never deleted"
            )


def _set_sqlite_pragmas(dbapi_connection: object, _connection_record: object) -> None:
    cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
    try:
        # Foreign keys ON makes the acyclic relation rule and every FK real.
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        # WAL lets readers continue while the single writer commits.
        cursor.execute("PRAGMA journal_mode=WAL")
    finally:
        cursor.close()


def create_db_engine(database_url: str, *, echo: bool = False) -> Engine:
    """Create an engine with the SQLite pragmas applied on every connection."""
    engine = create_engine(database_url, echo=echo, future=True)
    if engine.dialect.name == "sqlite":
        event.listen(engine, "connect", _set_sqlite_pragmas)
    return engine


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()
    return create_db_engine(settings.database_url, echo=settings.sql_echo)


@lru_cache
def _engine_for(database_url: str, echo: bool) -> Engine:
    """One cached engine per configured URL (used by background jobs)."""
    return create_db_engine(database_url, echo=echo)


@lru_cache
def get_sessionmaker() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), expire_on_commit=False, autoflush=False)


@contextmanager
def session_scope() -> Iterator[Session]:
    """One unit of work: commit on success, roll back on any exception."""
    session = get_sessionmaker()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@contextmanager
def session_scope_for(settings: Settings) -> Iterator[Session]:
    """Session scope for an explicit settings instance (background jobs).

    ``create_app(settings)`` may receive settings whose database differs from
    the process-wide cache; the media runner and monthly audit must follow the
    app's own configuration.
    """
    engine = _engine_for(settings.database_url, settings.sql_echo)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
