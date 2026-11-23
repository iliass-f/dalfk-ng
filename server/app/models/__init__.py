"""Import every model so ``Base.metadata`` is complete for Alembic and tests."""

from app.models.analytics import AnalyticsEvent
from app.models.catalog import Author, Book, Category, Edition, book_authors
from app.models.change_log import ChangeLog
from app.models.ingest import IngestJob
from app.models.jobs import Job
from app.models.order import Order
from app.models.site import SiteAsset
from app.models.staff import StaffAccount

__all__ = [
    "AnalyticsEvent",
    "Author",
    "Book",
    "Category",
    "ChangeLog",
    "Edition",
    "IngestJob",
    "Job",
    "Order",
    "SiteAsset",
    "StaffAccount",
    "book_authors",
]
