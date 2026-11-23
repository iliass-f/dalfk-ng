"""Story 1.2 schema contract: the migration is the source of truth.

These tests run the real ``alembic upgrade head`` against a temporary SQLite
file, then inspect what the database actually contains. They are deliberately
mechanical: naming, money types, relation columns and the absence of
out-of-scope tables must not drift as later stories add migrations.
"""

from pathlib import Path

from alembic import command
from alembic.config import Config
from app.db import create_db_engine
from sqlalchemy import Float, Integer, inspect, text

SERVER_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_TABLES = {
    "authors",
    "analytics_events",
    "book_authors",
    "books",
    "categories",
    "change_log",
    "editions",
    "ingest_jobs",
    # Story 2.1 accounts; the only authorization flag lives on the account.
    "staff_accounts",
    # Story 2.7 notification queue (owner recovery email; R2 parrot reuses).
    "jobs",
    # Story 1.17 site-owned pipeline assets (the About page's brand photo).
    "site_assets",
    # Story 1.9 search substrate; the `search_books_%` FTS shadow tables are
    # implementation detail and filtered below.
    "search_books",
    "search_index_meta",
    # Story 5.1 Order Ledger; payment fields are deliberately absent.
    "orders",
}


def _upgrade_head(db_path: Path) -> None:
    config = Config(str(SERVER_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVER_ROOT / "alembic"))
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    command.upgrade(config, "head")


def test_alembic_upgrade_creates_the_catalog_and_log_substrate(tmp_path: Path) -> None:
    db_path = tmp_path / "schema.db"
    _upgrade_head(db_path)
    engine = create_db_engine(f"sqlite:///{db_path}")
    try:
        tables = {
            table
            for table in inspect(engine).get_table_names()
            if not table.startswith("search_books_")
        } - {"alembic_version"}
        assert tables == EXPECTED_TABLES
        # Roles/permissions never arrive: the manager flag is one boolean.
        assert "roles" not in tables
        assert "permissions" not in tables
        assert "role_permissions" not in tables
    finally:
        engine.dispose()


def test_money_is_integer_centimes_and_no_float_exists(tmp_path: Path) -> None:
    db_path = tmp_path / "money.db"
    _upgrade_head(db_path)
    engine = create_db_engine(f"sqlite:///{db_path}")
    try:
        inspector = inspect(engine)
        for table_name in inspector.get_table_names():
            for column in inspector.get_columns(table_name):
                assert not isinstance(column["type"], Float), (
                    f"{table_name}.{column['name']} is a float; money stays integer"
                )

        edition_columns = {
            column["name"]: column["type"] for column in inspector.get_columns("editions")
        }
        assert isinstance(edition_columns["price_centimes"], Integer)

        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO books (title_ar, created_at, updated_at) "
                    "VALUES ('كتاب اختبار', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                )
            )
            book_id = connection.execute(text("SELECT last_insert_rowid()")).scalar_one()
            connection.execute(
                text(
                    "INSERT INTO editions "
                    "(book_id, slug, edition_number, price_centimes, is_current, "
                    " is_published, created_at, updated_at) "
                    "VALUES (:book_id, 'test-edition', 1, 7000, 0, 1, "
                    " CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
                ),
                {"book_id": book_id},
            )
            stored = connection.execute(
                text("SELECT price_centimes FROM editions WHERE slug = 'test-edition'")
            ).scalar_one()

        assert stored == 7000
        assert isinstance(stored, int)
    finally:
        engine.dispose()


def test_constraint_and_index_names_follow_the_convention(tmp_path: Path) -> None:
    db_path = tmp_path / "names.db"
    _upgrade_head(db_path)
    engine = create_db_engine(f"sqlite:///{db_path}")
    try:
        inspector = inspect(engine)

        for table_name in ("books", "editions", "change_log", "book_authors", "ingest_jobs"):
            for index in inspector.get_indexes(table_name):
                name = index["name"]
                assert name and name.startswith(("ix_", "uq_")), f"{table_name}: {name}"
            for foreign_key in inspector.get_foreign_keys(table_name):
                name = foreign_key["name"]
                assert name and name.startswith("fk_"), f"{table_name}: {name}"
            for check in inspector.get_check_constraints(table_name):
                name = check["name"]
                assert name and name.startswith("ck_"), f"{table_name}: {name}"

        # The M2M table is the one the epic names, not a generic association.
        assert "book_authors" in inspector.get_table_names()
        assert {column["name"] for column in inspector.get_columns("book_authors")} == {
            "book_id",
            "author_id",
            "ordinal",
        }
    finally:
        engine.dispose()
