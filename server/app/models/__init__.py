"""Import every model so ``Base.metadata`` is complete for Alembic and tests."""

from app.models.analytics import AnalyticsEvent
from app.models.catalog import Author, Book, Category, Edition, book_authors
from app.models.change_log import ChangeLog

__all__ = [
    "AnalyticsEvent",
    "Author",
    "Book",
    "Category",
    "ChangeLog",
    "Edition",
    "book_authors",
]
