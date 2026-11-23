"""Internal builder API (Story 1.5) — pagination, filters and the fences.

The tests drive the real FastAPI app against a seeded SQLite file, because the
listing queries are the contract the prerender depends on: if a page count or
a stock filter drifts, the builder silently publishes the wrong catalog.
"""

from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta

import pytest
from app.config import Settings, get_settings
from app.db import Base, create_db_engine
from app.main import create_app
from app.models.catalog import Edition
from app.models.change_log import ChangeLog
from app.models.enums import MediaKind, StockState
from app.models.site import SiteAsset
from app.seed import seed_catalog
from app.services import catalog
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture
def catalog_app(tmp_path, monkeypatch) -> Iterator[tuple[TestClient, sessionmaker[Session], Settings]]:
    url = f"sqlite:///{tmp_path / 'catalog.db'}"
    # Media-root override for the existence-checked variant fallback: the
    # cached settings must be rebuilt AFTER the env change and again after
    # the fixture tears down.
    monkeypatch.setenv("DALFK_MEDIA_ROOT", str(tmp_path / "media"))
    get_settings.cache_clear()
    media_root = tmp_path / "media"
    media_root.mkdir(exist_ok=True)
    engine = create_db_engine(url)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)

    session = factory()
    try:
        seed_catalog(session)
        # An honest empty shelf: a real category with no published work.
        catalog.create_category(session, slug="empty-shelf", name_ar="رف فارغ")
        session.commit()
    finally:
        session.close()

    settings = get_settings().model_copy(
        update={"database_url": url, "internal_api_token": None}
    )
    yield TestClient(create_app(settings)), factory, settings
    engine.dispose()
    get_settings.cache_clear()


def test_catalog_is_paginated_at_24_per_page(catalog_app) -> None:
    client, _, _ = catalog_app

    first = client.get("/api/internal/catalog")
    second = client.get("/api/internal/catalog", params={"page": 2})

    assert first.status_code == 200
    payload = first.json()
    assert payload["perPage"] == 24
    assert payload["totalItems"] == 50  # one card per work's current edition
    assert payload["totalPages"] == 3
    assert len(payload["items"]) == 24
    assert len(second.json()["items"]) == 24

    # No card is repeated across pages: pagination is stable.
    first_slugs = {item["slug"] for item in payload["items"]}
    second_slugs = {item["slug"] for item in second.json()["items"]}
    assert first_slugs.isdisjoint(second_slugs)


def test_catalog_cards_carry_the_book_card_fields(catalog_app) -> None:
    client, _, _ = catalog_app

    item = client.get("/api/internal/catalog").json()["items"][0]

    assert item["url"].startswith("/books/")
    assert item["titleAr"]
    assert item["authorLine"]
    assert isinstance(item["priceCentimes"], int)
    assert item["stockState"] in {"available", "on-order", "out-of-print"}
    assert item["category"]["slug"]
    # The card carries the work's published edition history (Story 1.8).
    assert item["editions"]
    assert item["editions"][0]["isCurrent"] is True


def test_stock_filter_returns_exact_sets(catalog_app) -> None:
    client, _, _ = catalog_app

    counts = client.get("/api/internal/catalog").json()["stockCounts"]
    for slug in ("available", "on-order", "out-of-print"):
        response = client.get("/api/internal/catalog", params={"stock": slug})
        payload = response.json()
        assert response.status_code == 200
        assert payload["totalItems"] == counts[slug]
        assert {item["stockState"] for item in payload["items"]} == {slug}

    bad = client.get("/api/internal/catalog", params={"stock": "metaphysical"})
    assert bad.status_code == 400


def test_superseded_editions_are_not_catalog_cards(catalog_app) -> None:
    client, _, _ = catalog_app

    payload = client.get("/api/internal/catalog").json()

    # 62 seeded editions, 50 works: only the current edition of each work is
    # browsable; the archive lives behind the book page (Story 1.6).
    assert payload["totalItems"] == 50


def test_category_listing_and_the_empty_shelf(catalog_app) -> None:
    client, _, _ = catalog_app

    category = client.get("/api/internal/catalog", params={"category": "civil-law"})
    assert category.status_code == 200
    assert category.json()["totalItems"] > 0
    assert all(
        item["category"]["slug"] == "civil-law" for item in category.json()["items"]
    )

    empty = client.get("/api/internal/catalog", params={"category": "empty-shelf"})
    assert empty.status_code == 200
    assert empty.json()["items"] == []
    assert empty.json()["totalItems"] == 0
    assert empty.json()["totalPages"] == 1

    missing = client.get("/api/internal/catalog", params={"category": "no-such-shelf"})
    assert missing.status_code == 404


def test_author_index_and_listing(catalog_app) -> None:
    client, _, _ = catalog_app

    authors = client.get("/api/internal/authors").json()["items"]
    assert len(authors) == 14
    author = next(entry for entry in authors if entry["bookCount"] > 0)

    detail = client.get(f"/api/internal/authors/{author['slug']}")
    assert detail.status_code == 200
    assert detail.json()["nameAr"] == author["nameAr"]
    assert detail.json()["bioExcerpt"]
    assert "<" not in detail.json()["bioExcerpt"]

    listing = client.get("/api/internal/catalog", params={"author": author["slug"]})
    assert listing.status_code == 200
    assert listing.json()["totalItems"] == author["bookCount"]
    assert all(
        author["slug"] in {entry["slug"] for entry in item["authors"]}
        for item in listing.json()["items"]
    )
    # Works carry their published editions for the author page strip.
    assert all(item["editions"] for item in listing.json()["items"])


def test_author_share_image_comes_from_their_first_cover(catalog_app) -> None:
    client, factory, _ = catalog_app

    # The seed has no media; attach a pipeline-shaped cover to one of the
    # author's editions and the share card gains its 1200px JPEG sibling.
    session = factory()
    try:
        before = client.get("/api/internal/authors/abdellah-mrabet").json()
        assert before["ogImageUrl"] is None

        edition = session.query(Edition).filter(Edition.slug == "code-civil-marocain-2024").one()
        assert edition.id is not None
        hash_value = "abcdef0123456789"
        catalog.set_media_path(
            session,
            edition,
            MediaKind.COVER_FRONT,
            f"/media/books/{edition.book_id}/cover-front.{hash_value}.webp",
            hash_value=hash_value,
            watermark_verified=True,
        )
        session.commit()
    finally:
        session.close()

    with_cover = client.get("/api/internal/authors/abdellah-mrabet").json()
    assert with_cover["ogImageUrl"].endswith(".jpg")
    assert "/cover-front." in with_cover["ogImageUrl"]


def test_author_detail_sanitizes_bio_and_serves_a_photo_variant(catalog_app) -> None:
    client, factory, settings = catalog_app
    photo = "/media/authors/77/photo.abcdef0123456789.webp"
    variant = settings.media_root / "authors/77/photo.abcdef0123456789.w360.webp"
    variant.parent.mkdir(parents=True, exist_ok=True)
    variant.write_bytes(b"variant")

    session = factory()
    try:
        catalog.create_author(
            session,
            slug="migrated-author",
            name_ar="مؤلف مهاجر",
            bio="<p>سيرة <script>alert(1)</script><strong>موثقة</strong></p>",
            photo_path=photo,
        )
        session.commit()
    finally:
        session.close()

    payload = client.get("/api/internal/authors/migrated-author").json()

    assert payload["bioHtml"].startswith("<p>")
    assert "<strong>موثقة</strong>" in payload["bioHtml"]
    assert "alert" not in payload["bioHtml"]
    assert "<script" not in payload["bioHtml"].lower()
    assert payload["photoUrl"].endswith(".w360.webp")


def test_every_author_has_a_page_even_before_their_first_work(catalog_app) -> None:
    client, factory, _ = catalog_app

    session = factory()
    try:
        catalog.create_author(session, slug="lonely-author", name_ar="مؤلف بلا أعمال")
        session.commit()
    finally:
        session.close()

    paths = client.get("/api/internal/sitemap").json()["paths"]
    assert "/authors/lonely-author" in paths

    detail = client.get("/api/internal/authors/lonely-author")
    assert detail.status_code == 200
    assert detail.json()["bookCount"] == 0
    assert detail.json()["ogImageUrl"] is None

    listing = client.get("/api/internal/catalog", params={"author": "lonely-author"})
    assert listing.status_code == 200
    assert listing.json()["items"] == []
    assert listing.json()["totalItems"] == 0


def test_sitemap_lists_canonical_paths_only(catalog_app) -> None:
    client, _, _ = catalog_app

    payload = client.get("/api/internal/sitemap").json()
    paths = payload["paths"]

    assert {"/", "/catalog", "/catalog/page/2", "/categories", "/authors"} <= set(paths)
    assert "/about" in paths
    assert "/categories/civil-law" in paths
    assert "/sitemap.xml" in paths
    assert all("stock=" not in path for path in paths)
    assert all("/page/1" not in path for path in paths)


def test_prerender_set_includes_stock_views_the_chips_link_to(catalog_app) -> None:
    """The filter chips render real /stock/ links; the builder must emit them.

    The canonical list (sitemap.xml) stays stock-free — every filter view
    canonicalises to its unfiltered listing — while ``prerender`` is the
    superset Caddy's file_server must be able to serve without a 404.
    """
    client, _, _ = catalog_app

    payload = client.get("/api/internal/sitemap").json()

    assert payload["paths"] <= payload["prerender"]
    for stock in ("available", "on-order", "out-of-print"):
        assert f"/catalog/stock/{stock}" in payload["prerender"]
        assert f"/categories/civil-law/stock/{stock}" in payload["prerender"]
    assert all("/stock/" not in path for path in payload["paths"])


def test_site_asset_endpoint_serves_the_prerendered_about_photo(catalog_app) -> None:
    """Story 1.17 — the About page reads its brand photo from the pipeline.

    The asset row is written only by the ingest runner, so the endpoint is a
    plain read: the builder prerenders the hash-versioned URL (never a query
    string) and intrinsic dimensions for a layout-shift-free <img>.
    """
    client, factory, _ = catalog_app

    assert client.get("/api/internal/site-assets/about-books").status_code == 404

    with factory() as session:
        session.add(
            SiteAsset(
                key="about-books",
                media_kind=MediaKind.BRAND_PHOTO,
                path="/media/brand/about-books.0123456789abcdef.webp",
                hash="0123456789abcdef",
                width=1024,
                height=683,
                verified=True,
            )
        )
        session.commit()

    payload = client.get("/api/internal/site-assets/about-books")
    assert payload.status_code == 200
    body = payload.json()
    assert body["key"] == "about-books"
    assert body["url"] == "/media/brand/about-books.0123456789abcdef.webp"
    assert body["ogUrl"] == "/media/brand/about-books.0123456789abcdef.jpg"
    assert body["width"] == 1024
    assert body["height"] == 683
    assert body["verified"] is True


def test_internal_api_token_is_a_second_fence(catalog_app) -> None:
    _, _, settings = catalog_app
    secured = settings.model_copy(
        update={"internal_api_token": SecretStr("builder-only-token")}
    )
    client = TestClient(create_app(secured))

    assert client.get("/api/internal/catalog").status_code == 401
    assert (
        client.get(
            "/api/internal/catalog",
            headers={"X-Internal-Token": "wrong"},
        ).status_code
        == 401
    )
    assert (
        client.get(
            "/api/internal/catalog",
            headers={"X-Internal-Token": "builder-only-token"},
        ).status_code
        == 200
    )


def test_rebuild_state_moves_when_the_catalog_changes(catalog_app) -> None:
    client, factory, _ = catalog_app

    before = client.get("/api/internal/rebuild-state").json()
    assert before["ingestActive"] is False
    assert int(before["revision"]) > 0

    session = factory()
    try:
        edition = (
            session.query(Edition).filter(Edition.is_current.is_(True)).first()
        )
        assert edition is not None
        catalog.set_stock_state(session, edition, StockState.ON_ORDER)
        session.commit()
    finally:
        session.close()

    after = client.get("/api/internal/rebuild-state").json()
    assert int(after["revision"]) > int(before["revision"])


def test_book_detail_answers_the_nine_fr2_fields(catalog_app) -> None:
    client, _, _ = catalog_app

    response = client.get("/api/internal/books/code-civil-marocain-2024")
    assert response.status_code == 200
    payload = response.json()

    # The nine FR-2 fields, each carrying real data (the cover falls back to a
    # fixed-aspect placeholder on the page when no asset is stored yet).
    assert payload["titleAr"] == "القانون المدني المغربي"
    assert "coverUrl" in payload
    assert payload["authorLine"] == "عبد الله المرابط"
    assert payload["editionNumber"] == 3
    assert payload["printDate"] == "2024-06-15"
    assert payload["stockState"] == "available"
    assert payload["priceCentimes"] == 12000
    assert payload["attributionKind"] == "published_by"
    assert payload["authors"][0]["slug"] == "abdellah-mrabet"


def test_current_edition_passport_is_current_without_a_successor(catalog_app) -> None:
    client, _, _ = catalog_app

    payload = client.get("/api/internal/books/code-civil-marocain-2024").json()
    assert payload["isCurrent"] is True
    assert payload["passportState"] == "current"
    assert payload["successor"] is None
    assert payload["archiveYear"] is None

    # A current edition that has sold out is still current — the stamp stays,
    # and the stock chip is the only place «نفدت» is stated.
    sold_out = client.get("/api/internal/books/travail-maritime-2020").json()
    assert sold_out["isCurrent"] is True
    assert sold_out["passportState"] == "current"
    assert sold_out["stockState"] == "out-of-print"
    assert sold_out["archiveYear"] is None


def test_superseded_edition_keeps_its_page_and_a_one_hop_successor(catalog_app) -> None:
    client, _, _ = catalog_app

    payload = client.get("/api/internal/books/code-civil-marocain-2018").json()
    assert payload["isCurrent"] is False
    assert payload["passportState"] == "superseded"
    assert payload["archiveYear"] == 2018
    assert payload["successor"] == {
        "slug": "code-civil-marocain-2021",
        "url": "/books/code-civil-marocain-2021",
        "editionNumber": 2,
    }


def test_superseded_edition_without_a_relation_is_unlinked(catalog_app) -> None:
    client, factory, _ = catalog_app

    session = factory()
    try:
        book = catalog.create_book(
            session, title_ar="طبعة بلا خلف", description="للاختبار فقط."
        )
        edition = catalog.create_edition(
            session,
            book,
            slug="orphan-archive-2020",
            edition_number=1,
            print_date=date(2020, 3, 15),
            price_centimes=5000,
            stock_state=StockState.AVAILABLE,
        )
        catalog.publish_edition(session, edition)
        session.commit()
    finally:
        session.close()

    payload = client.get("/api/internal/books/orphan-archive-2020").json()
    assert payload["passportState"] == "unlinked"
    assert payload["archiveYear"] == 2020
    assert payload["successor"] is None


def test_unpublished_editions_are_not_public_book_pages(catalog_app) -> None:
    client, factory, _ = catalog_app

    session = factory()
    try:
        book = catalog.create_book(session, title_ar="مسودة غير منشورة")
        catalog.create_edition(
            session,
            book,
            slug="draft-does-not-exist",
            edition_number=1,
            price_centimes=5000,
            stock_state=StockState.AVAILABLE,
        )
        session.commit()
    finally:
        session.close()

    assert client.get("/api/internal/books/draft-does-not-exist").status_code == 404
    assert client.get("/api/internal/books/no-such-book").status_code == 404


def test_attribution_kinds_survive_to_the_book_page(catalog_app) -> None:
    client, _, _ = catalog_app

    distributed = client.get("/api/internal/books/travail-maritime-2020").json()
    assert distributed["attributionKind"] == "distributed_for"
    assert distributed["attributionName"] == "المكتبة القانونية بالدار البيضاء"

    co_published = client.get("/api/internal/books/finances-publiques-2023").json()
    assert co_published["attributionKind"] == "co_published"
    assert co_published["attributionName"] == "معهد الدراسات الإدارية"


def test_sitemap_lists_every_published_edition_but_no_draft(catalog_app) -> None:
    client, _, _ = catalog_app

    paths = client.get("/api/internal/sitemap").json()["paths"]
    assert "/books/code-civil-marocain-2024" in paths
    assert "/books/code-civil-marocain-2018" in paths  # archive stays crawlable
    assert "/books/draft-does-not-exist" not in paths


def test_book_page_description_and_inspection_assets(catalog_app) -> None:
    client, factory, _ = catalog_app

    # The seeded first work carries rich HTML; the payload sanitizes it and
    # ships no script even though the author wrote one.
    payload = client.get("/api/internal/books/code-civil-marocain-2024").json()
    assert payload["descriptionHtml"].startswith("<p>")
    assert "<ul>" in payload["descriptionHtml"]
    assert "<script" not in payload["descriptionHtml"]
    # The head never gets WYSIWYG: a flattened, word-bounded excerpt instead.
    assert payload["descriptionExcerpt"].startswith("شرح تحليلي")
    assert "<" not in payload["descriptionExcerpt"]

    session = factory()
    try:
        edition = session.query(Edition).filter(Edition.slug == "code-civil-marocain-2024").one()
        assert edition.id is not None
        hash_value = "abcdef0123456789"
        for kind, filename in (
            (MediaKind.COVER_FRONT, f"cover-front.{hash_value}.webp"),
            (MediaKind.COVER_BACK, f"cover-back.{hash_value}.webp"),
            (MediaKind.SUMMARY, f"summary.{hash_value}.pdf"),
        ):
            catalog.set_media_path(
                session,
                edition,
                kind,
                f"/media/books/{edition.id}/{filename}",
                hash_value=hash_value,
                watermark_verified=True,
            )
        session.commit()
    finally:
        session.close()

    # Breakpoint siblings exist on disk only when the source scan was at least
    # that wide (the ingest never upscales). Create them so the width-variant
    # URL assertions hold; the fallback case is asserted further below.
    hash_dir = get_settings().media_root / f"books/{edition.id}"
    hash_dir.mkdir(parents=True, exist_ok=True)
    for filename in (
        f"cover-front.{hash_value}.w640.webp",
        f"cover-back.{hash_value}.w640.webp",
        f"cover-front.{hash_value}.w1024.webp",
        f"cover-back.{hash_value}.w1024.webp",
    ):
        (hash_dir / filename).write_bytes(b"")
    inspected = client.get("/api/internal/books/code-civil-marocain-2024").json()
    assert inspected["summaryUrl"].endswith(".pdf")
    assert len(inspected["jacketShots"]) == 2
    assert [shot["kind"] for shot in inspected["jacketShots"]] == ["front", "back"]
    assert inspected["coverBackUrl"].endswith(".w640.webp")
    assert inspected["jacketShots"][0]["url"].endswith(".w1024.webp")
    assert inspected["ogImageUrl"].endswith(".jpg")
    assert ".w" not in inspected["ogImageUrl"]  # the pipeline's 1200px OG sibling

    # A book without a summary exposes no summary URL, so the page can omit
    # the look-inside action entirely (no dead button).
    no_summary = client.get("/api/internal/books/wajiz-civil-2023").json()
    assert no_summary["summaryUrl"] is None
    assert no_summary["jacketShots"] == []


def test_book_page_fold_contract_360x640(catalog_app) -> None:
    """The 50-title fixture set answers every FR-2 field from one payload.

    The pixel measurement lives in the web fold-contract suite; this test is
    the data half of the same contract — no seeded title may reach the builder
    missing a field the 360×640 view is required to show.
    """
    client, _, _ = catalog_app

    paths = client.get("/api/internal/sitemap").json()["paths"]
    book_paths = [path for path in paths if path.startswith("/books/")]
    assert len(book_paths) == 62  # 50 works; 12 archived editions

    required = {
        "titleAr",
        "coverUrl",
        "authorLine",
        "editionNumber",
        "printDate",
        "stockState",
        "priceCentimes",
        "attributionKind",
        "slug",  # the order path is built from the canonical slug
    }
    for path in book_paths:
        payload = client.get(f"/api/internal{path}").json()
        assert required <= payload.keys(), path
        assert payload["titleAr"], path
        assert payload["authorLine"], path
        assert payload["editionNumber"] >= 1, path
        assert payload["printDate"], path
        assert payload["priceCentimes"] >= 0, path


def test_whats_new_shelf_is_dated_newest_first_and_one_per_book(catalog_app) -> None:
    client, _, _ = catalog_app

    response = client.get("/api/internal/whats-new")
    assert response.status_code == 200
    payload = response.json()

    assert payload["windowDays"] == 30
    entries = payload["entries"]
    assert 0 < len(entries) <= 12
    dates = [entry["date"] for entry in entries]
    assert dates == sorted(dates, reverse=True)
    assert len({entry["book"]["slug"] for entry in entries}) == len(entries)
    assert {entry["kind"] for entry in entries} <= {"new-edition", "restock"}
    for entry in entries:
        assert entry["book"]["url"].startswith("/books/")
        assert entry["book"]["stockState"] in {
            "available",
            "on-order",
            "out-of-print",
        }


def test_whats_new_excludes_changes_older_than_thirty_days(catalog_app) -> None:
    client, factory, _ = catalog_app
    revived_slug = ""

    session = factory()
    try:
        session.execute(
            text("UPDATE change_log SET occurred_at = :old"),
            {"old": (datetime.now(UTC) - timedelta(days=45)).isoformat()},
        )
        latest = (
            session.query(ChangeLog)
            .filter(
                ChangeLog.event.in_(["edition_published", "stock_changed"]),
                ChangeLog.book_id.isnot(None),
            )
            .order_by(ChangeLog.id.desc())
            .first()
        )
        assert latest is not None and latest.edition_id is not None
        revived = session.query(Edition).filter(Edition.id == latest.edition_id).one()
        revived_slug = revived.slug
        session.execute(
            text("UPDATE change_log SET occurred_at = :recent WHERE id = :id"),
            {"recent": datetime.now(UTC).isoformat(), "id": latest.id},
        )
        session.commit()
    finally:
        session.close()

    entries = client.get("/api/internal/whats-new").json()["entries"]
    assert len(entries) == 1
    assert entries[0]["book"]["slug"] == revived_slug


def test_whats_new_empty_state_when_nothing_is_recent(catalog_app) -> None:
    client, factory, _ = catalog_app

    session = factory()
    try:
        session.execute(
            text("UPDATE change_log SET occurred_at = :old"),
            {"old": (datetime.now(UTC) - timedelta(days=31)).isoformat()},
        )
        session.commit()
    finally:
        session.close()

    payload = client.get("/api/internal/whats-new").json()
    assert payload["entries"] == []


def test_whats_new_includes_restocks_but_not_stock_loss(catalog_app) -> None:
    client, factory, _ = catalog_app

    session = factory()
    try:
        edition = (
            session.query(Edition).filter(Edition.slug == "code-travail-2023").one()
        )
        catalog.set_stock_state(session, edition, StockState.ON_ORDER)
        catalog.set_stock_state(session, edition, StockState.AVAILABLE)
        session.commit()
    finally:
        session.close()

    entries = client.get("/api/internal/whats-new").json()["entries"]
    entry = next(
        item for item in entries if item["book"]["slug"] == "code-travail-2023"
    )
    assert entry["kind"] == "restock"
    assert entry["book"]["stockState"] == "available"

    # A later loss is not itself a shelf event; the book keeps its restock
    # entry until the 30-day window closes, and the chip stays honest.
    session = factory()
    try:
        edition = (
            session.query(Edition).filter(Edition.slug == "code-travail-2023").one()
        )
        catalog.set_stock_state(session, edition, StockState.OUT_OF_PRINT)
        session.commit()
    finally:
        session.close()

    entries = client.get("/api/internal/whats-new").json()["entries"]
    entry = next(
        item for item in entries if item["book"]["slug"] == "code-travail-2023"
    )
    assert entry["book"]["stockState"] == "out-of-print"
