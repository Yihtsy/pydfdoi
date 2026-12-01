from pypdf import PdfReader, PdfWriter
import pytest
from pathlib import Path

import pydfdoi.processing as processing
from pydfdoi.book import BookPageMetadata, IsbnRecord
from pydfdoi.page_prefixes import PdfPagePrefixInfo, extract_article_number
from pydfdoi.pdf import PdfExtractedMetadata


def _blank_pdf_with_doi(path, doi="10.1000/example", pages=2):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=72, height=72)
    writer.add_metadata({"/doi": doi})
    with path.open("wb") as output:
        writer.write(output)


def test_page_label_mode_writes_metadata_and_journal_labels(tmp_path, monkeypatch):
    path = tmp_path / "Readable Article.pdf"
    _blank_pdf_with_doi(path, pages=2)
    monkeypatch.setattr(
        "pydfdoi.page_labels.fetch_crossref_item",
        lambda doi: {"type": "journal-article", "page": "10-11"},
    )

    result = processing.process_crossref_page_labels(path)

    reader = PdfReader(str(path))
    assert result.ok is True
    assert result.doi == "10.1000/example"
    assert reader.metadata["/doi"] == "10.1000/example"
    assert reader.metadata["/doiURL"] == "https://doi.org/10.1000/example"
    assert reader.metadata["/Title"] == "Readable Article"
    assert reader.page_labels == ["10", "11"]


def test_page_label_only_mode_does_not_update_metadata(tmp_path, monkeypatch):
    path = tmp_path / "Readable Article.pdf"
    _blank_pdf_with_doi(path, pages=2)
    monkeypatch.setattr(
        "pydfdoi.page_labels.fetch_crossref_item",
        lambda doi: {"type": "journal-article", "page": "10-11"},
    )

    result = processing.process_crossref_page_labels(path, update_metadata=False)

    reader = PdfReader(str(path))
    assert result.ok is True
    assert result.doi == "10.1000/example"
    assert reader.metadata["/doi"] == "10.1000/example"
    assert "/doiURL" not in reader.metadata
    assert "/Title" not in reader.metadata
    assert reader.page_labels == ["10", "11"]


def test_page_label_mode_writes_metadata_but_skips_books(tmp_path, monkeypatch):
    path = tmp_path / "Readable Book.pdf"
    _blank_pdf_with_doi(path, pages=2)
    monkeypatch.setattr(
        "pydfdoi.page_labels.fetch_crossref_item",
        lambda doi: {"type": "book", "page": "10-11"},
    )

    result = processing.process_crossref_page_labels(path)

    reader = PdfReader(str(path))
    assert result.ok is True
    assert result.doi == "10.1000/example"
    assert reader.metadata["/doi"] == "10.1000/example"
    assert reader.metadata["/doiURL"] == "https://doi.org/10.1000/example"
    assert reader.page_labels == ["1", "2"]


def test_page_label_mode_writes_metadata_but_skips_article_numbers(tmp_path, monkeypatch):
    path = tmp_path / "Readable Article Number.pdf"
    _blank_pdf_with_doi(path, pages=2)
    monkeypatch.setattr(
        "pydfdoi.page_labels.fetch_crossref_item",
        lambda doi: {"type": "journal-article", "page": "e12345", "article-number": "e12345"},
    )

    result = processing.process_crossref_page_labels(path)

    reader = PdfReader(str(path))
    assert result.ok is True
    assert result.doi == "10.1000/example"
    assert reader.metadata["/doi"] == "10.1000/example"
    assert reader.metadata["/doiURL"] == "https://doi.org/10.1000/example"
    assert reader.page_labels == ["1", "2"]


def test_page_label_mode_accepts_proceedings_articles(tmp_path, monkeypatch):
    path = tmp_path / "Conference Paper.pdf"
    _blank_pdf_with_doi(path, pages=2)
    monkeypatch.setattr(
        "pydfdoi.page_labels.fetch_crossref_item",
        lambda doi: {"type": "proceedings-article", "page": "40-41"},
    )

    result = processing.process_crossref_page_labels(path, update_metadata=False)

    reader = PdfReader(str(path))
    assert result.ok is True
    assert reader.page_labels == ["40", "41"]


def test_rename_by_citation_only_renames_without_writing_metadata(tmp_path, monkeypatch):
    path = tmp_path / "Original.pdf"
    _blank_pdf_with_doi(path, doi="10.1000/example")
    monkeypatch.setattr(
        processing,
        "fetch_crossref_item",
        lambda doi: {
            "type": "journal-article",
            "author": [{"family": "Smith"}, {"family": "Chen"}],
            "published-print": {"date-parts": [[2024]]},
            "title": ["A Useful Paper"],
        },
    )
    target = processing.rename_by_citation(path)

    assert target.name == "Smith & Chen 2024 A Useful Paper.pdf"
    assert target.exists()
    assert not path.exists()
    reader = PdfReader(str(target))
    assert reader.metadata["/doi"] == "10.1000/example"
    assert "/doiURL" not in reader.metadata
    assert not any(key.startswith("/isbn_") for key in reader.metadata)


def test_rename_by_citation_uses_copyright_year_for_whole_books(tmp_path, monkeypatch):
    path = tmp_path / "Original.pdf"
    _blank_pdf_with_doi(path, doi="10.1000/book")
    monkeypatch.setattr(
        processing,
        "fetch_crossref_item",
        lambda doi: {
            "type": "book",
            "author": [{"family": "Smith"}],
            "created": {"date-parts": [[2021]]},
            "title": ["The Book"],
        },
    )
    monkeypatch.setattr(
        processing,
        "_extract_book_copyright_year",
        lambda path, max_pages: 2019,
    )

    target = processing.rename_by_citation(path)

    assert target.name == "Smith 2019 The Book.pdf"

def test_rename_by_citation_uses_available_name_when_target_exists(tmp_path, monkeypatch):
    path = tmp_path / "Original.pdf"
    existing = tmp_path / "Smith 2024 A Useful Paper.pdf"
    _blank_pdf_with_doi(path, doi="10.1000/example")
    _blank_pdf_with_doi(existing, doi="10.1000/example")
    monkeypatch.setattr(
        processing,
        "fetch_crossref_item",
        lambda doi: {
            "type": "journal-article",
            "author": [{"family": "Smith"}],
            "published-print": {"date-parts": [[2024]]},
            "title": ["A Useful Paper"],
        },
    )

    target = processing.rename_by_citation(path)

    assert target.name == "Smith 2024 A Useful Paper (2).pdf"
    assert target.exists()
    assert not path.exists()
    assert existing.exists()


def test_book_metadata_mode_requires_doi_before_isbn_fields(tmp_path, monkeypatch):
    path = tmp_path / "Book.pdf"
    _blank_pdf_with_doi(path)
    extracted = PdfExtractedMetadata(
        book=BookPageMetadata(
            isbn_records=(IsbnRecord("978-1-032-73189-6", "hardcover"),),
            copyright_year=2025,
        )
    )
    monkeypatch.setattr(processing, "update_pdf_metadata", lambda *args, **kwargs: extracted)

    result = processing.process_pdf_metadata_only(path)

    assert result.ok is False
    assert result.doi is None
    assert result.error == "DOI not found; ISBN scan skipped"


def test_doi_metadata_only_uses_doi_focused_writer(tmp_path, monkeypatch):
    path = tmp_path / "Article.pdf"
    _blank_pdf_with_doi(path)
    calls = []
    monkeypatch.setattr(
        processing,
        "capture_and_write_doi_metadata",
        lambda target, **kwargs: calls.append((Path(target), kwargs)) or "10.1000/example",
    )

    result = processing.process_pdf_doi_metadata_only(path, max_pages=7)

    assert result.ok is True
    assert result.doi == "10.1000/example"
    assert calls == [(path.resolve(), {"max_pages": 7, "dry_run": False})]


def test_extract_article_number_matches_original_page_sorting_rules():
    assert extract_article_number("e12345") == 12345
    assert extract_article_number("730-732") == 730
    assert extract_article_number("S10-S12") == 10
    assert extract_article_number(None) == 999999
    assert extract_article_number("article-number") == 999999


def test_process_page_prefixes_sorts_and_renames_by_article_number(tmp_path, monkeypatch):
    early = tmp_path / "Early.pdf"
    late = tmp_path / "Late.pdf"
    early.write_bytes(b"%PDF-1.4\n")
    late.write_bytes(b"%PDF-1.4\n")

    def fake_extract(path, **kwargs):
        path = Path(path)
        if path.name == "Early.pdf":
            return PdfPagePrefixInfo(path, "10.1000/early", "Smith", "2024", "10-12", 10)
        return PdfPagePrefixInfo(path, "10.1000/late", "Chen", "2024", "20-22", 20)

    monkeypatch.setattr(processing, "extract_page_prefix_info", fake_extract)

    results = processing.process_page_prefixes([late, early])

    assert all(result.ok for result in results)
    assert (tmp_path / "01_Early.pdf").exists()
    assert (tmp_path / "02_Late.pdf").exists()
    assert not early.exists()
    assert not late.exists()


def test_process_page_prefixes_reports_existing_target_without_renaming(tmp_path, monkeypatch):
    original = tmp_path / "Article.pdf"
    existing = tmp_path / "01_Article.pdf"
    original.write_bytes(b"%PDF-1.4\n")
    existing.write_bytes(b"%PDF-1.4\n")

    monkeypatch.setattr(
        processing,
        "extract_page_prefix_info",
        lambda path, **kwargs: PdfPagePrefixInfo(Path(path), "10.1000/example", "Smith", "2024", "10-12", 10),
    )

    results = processing.process_page_prefixes([original])

    assert results[0].ok is False
    assert "Target file already exists" in results[0].error
    assert original.exists()
    assert existing.exists()


def test_process_page_prefixes_reorders_existing_numeric_prefixes_without_collisions(tmp_path, monkeypatch):
    late = tmp_path / "01_Late.pdf"
    early = tmp_path / "02_Early.pdf"
    late.write_bytes(b"%PDF-1.4\n")
    early.write_bytes(b"%PDF-1.4\n")

    def fake_extract(path, **kwargs):
        path = Path(path)
        article_num = 10 if "Early" in path.name else 20
        return PdfPagePrefixInfo(path, "10.1000/example", "Smith", "2024", str(article_num), article_num)

    monkeypatch.setattr(processing, "extract_page_prefix_info", fake_extract)

    results = processing.process_page_prefixes([late, early])

    assert all(result.ok for result in results)
    assert (tmp_path / "01_Early.pdf").exists()
    assert (tmp_path / "02_Late.pdf").exists()
    assert len(list(tmp_path.glob("*.pdf"))) == 2
