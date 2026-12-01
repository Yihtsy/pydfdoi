from pathlib import Path

import pydfdoi.metadata as metadata
from pydfdoi.book import BookPageMetadata, IsbnRecord


def test_capture_journal_doi_accepts_journal_article(monkeypatch):
    monkeypatch.setattr(metadata, "extract_doi", lambda path, max_pages=3: "10.1038/example")
    monkeypatch.setattr(
        metadata,
        "fetch_crossref_item",
        lambda doi: {"type": "journal-article", "title": ["Paper"], "publisher": "Nature Portfolio"},
    )

    captured = metadata.capture_journal_doi(Path("paper.pdf"))

    assert captured is not None
    assert captured.requested_kind == "journal"
    assert captured.work_type == "journal-article"
    assert captured.publisher_abbreviation == "Nature"


def test_capture_book_doi_rejects_journal_article(monkeypatch):
    monkeypatch.setattr(metadata, "extract_doi", lambda path, max_pages=3: "10.1038/example")
    monkeypatch.setattr(metadata, "fetch_crossref_item", lambda doi: {"type": "journal-article"})
    monkeypatch.setattr(metadata, "count_pdf_pages", lambda path: 12)

    assert metadata.capture_book_doi(Path("paper.pdf")) is None


def test_capture_doi_metadata_accepts_unknown_type_without_crossref(monkeypatch):
    monkeypatch.setattr(metadata, "extract_doi", lambda path, max_pages=3: "10.1109/example")

    captured = metadata.capture_doi_metadata(Path("paper.pdf"), query_crossref=False)

    assert captured is not None
    assert captured.requested_kind == "any"
    assert captured.publisher_abbreviation == "IEEE"


def test_classify_by_page_count_uses_article_limit():
    assert metadata.classify_by_page_count(20) == "journal"
    assert metadata.classify_by_page_count(120) == "book"
    assert metadata.classify_by_page_count(None) is None


def test_capture_doi_metadata_uses_page_guess_without_crossref(monkeypatch):
    monkeypatch.setattr(metadata, "count_pdf_pages", lambda path: 120)
    monkeypatch.setattr(metadata, "extract_doi", lambda path, max_pages=3: "10.1007/example")

    captured = metadata.capture_doi_metadata(Path("book.pdf"), query_crossref=False)

    assert captured is not None
    assert captured.inferred_kind == "book"
    assert captured.classification_source == "page-count"
    assert captured.page_count == 120


def test_capture_doi_metadata_crossref_overrides_page_guess(monkeypatch):
    monkeypatch.setattr(metadata, "count_pdf_pages", lambda path: 200)
    monkeypatch.setattr(metadata, "extract_doi", lambda path, max_pages=3: "10.1038/example")
    monkeypatch.setattr(metadata, "fetch_crossref_item", lambda doi: {"type": "journal-article"})

    captured = metadata.capture_doi_metadata(Path("long-article.pdf"))

    assert captured is not None
    assert captured.inferred_kind == "journal"
    assert captured.classification_source == "crossref"
    assert captured.page_count == 200


def test_capture_book_doi_scans_more_pages_by_default(monkeypatch):
    seen = {}

    def fake_extract_doi(path, max_pages=3):
        seen["max_pages"] = max_pages
        return "10.1007/example"

    monkeypatch.setattr(metadata, "count_pdf_pages", lambda path: 240)
    monkeypatch.setattr(metadata, "extract_doi", fake_extract_doi)
    monkeypatch.setattr(metadata, "fetch_crossref_item", lambda doi: {"type": "book"})

    captured = metadata.capture_book_doi(Path("book.pdf"))

    assert captured is not None
    assert seen["max_pages"] == metadata.BOOK_MAX_PAGES
    assert captured.inferred_kind == "book"


def test_capture_book_doi_accepts_unknown_crossref_type_when_page_guess_is_book(monkeypatch):
    monkeypatch.setattr(metadata, "count_pdf_pages", lambda path: 240)
    monkeypatch.setattr(metadata, "extract_doi", lambda path, max_pages=3: "10.1007/example")
    monkeypatch.setattr(metadata, "fetch_crossref_item", lambda doi: {"type": "dataset", "publisher": "Springer Nature Switzerland AG"})

    monkeypatch.setattr(
        metadata,
        "extract_book_metadata",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("ISBN extraction must not run")),
    )

    captured = metadata.capture_book_doi(Path("book.pdf"))

    assert captured is not None
    assert captured.inferred_kind == "book"
    assert captured.classification_source == "page-count"
    assert captured.publisher_abbreviation == "Springer"
    assert captured.isbn_records == ()


def test_capture_book_doi_includes_copyright_page_metadata(monkeypatch):
    monkeypatch.setattr(metadata, "count_pdf_pages", lambda path: 240)
    monkeypatch.setattr(metadata, "extract_doi", lambda path, max_pages=3: "10.4324/example")
    monkeypatch.setattr(metadata, "fetch_crossref_item", lambda doi: {"type": "book"})
    monkeypatch.setattr(
        metadata,
        "extract_book_metadata",
        lambda path, max_pages=20: BookPageMetadata(
            isbn_records=(IsbnRecord("978-1-032-73189-6", "hardcover"),),
            copyright_year=2025,
        ),
    )

    captured = metadata.capture_book_doi(Path("book.pdf"))

    assert captured is not None
    assert captured.isbn_hardcover == "978-1-032-73189-6"
    assert captured.copyright_year == 2025


def test_extract_prefix_api_is_primary_and_capture_name_stays_compatible(monkeypatch):
    monkeypatch.setattr(metadata, "count_pdf_pages", lambda path: 240)
    monkeypatch.setattr(metadata, "extract_doi", lambda path, max_pages=3: "10.4324/example")
    monkeypatch.setattr(metadata, "fetch_crossref_item", lambda doi: {"type": "book"})
    monkeypatch.setattr(metadata, "extract_book_metadata", lambda path, max_pages=20: BookPageMetadata())

    extracted = metadata.extract_book_doi_metadata(Path("book.pdf"))
    compatible = metadata.capture_book_doi(Path("book.pdf"))

    assert extracted is not None
    assert compatible == extracted
