from pypdf import PdfReader, PdfWriter

from pydfdoi.book import BookPageMetadata, IsbnRecord
import pydfdoi.pdf as pdf_module
from pydfdoi.pdf import capture_and_write_doi_metadata, extract_doi, update_pdf_metadata, write_pdf_metadata


def test_capture_and_write_doi_metadata_sets_doi_url_title_and_open_page(tmp_path, monkeypatch):
    path = tmp_path / "Readable File Name.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.add_metadata({"/doi": "10.1000/example", "/doiURL": "https://doi.org/10.9999/wrong"})
    with path.open("wb") as output:
        writer.write(output)

    monkeypatch.setattr(
        pdf_module,
        "extract_book_metadata",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("ISBN extraction must not run")),
    )

    doi = capture_and_write_doi_metadata(path)

    reader = PdfReader(str(path))
    assert doi == "10.1000/example"
    assert reader.metadata["/doi"] == "10.1000/example"
    assert reader.metadata["/doiURL"] == "https://doi.org/10.1000/example"
    assert reader.metadata["/Title"] == "Readable File Name"


def test_update_pdf_metadata_skips_isbn_scan_for_nonbook_crossref_type(tmp_path, monkeypatch):
    path = tmp_path / "Article.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.add_metadata({"/doi": "10.1000/article"})
    with path.open("wb") as output:
        writer.write(output)

    monkeypatch.setattr(pdf_module, "fetch_crossref_item", lambda doi: {"type": "journal-article"})
    monkeypatch.setattr(
        pdf_module,
        "extract_book_metadata",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("ISBN extraction must not run")),
    )

    extracted = update_pdf_metadata(path)

    assert extracted.doi == "10.1000/article"
    assert extracted.isbn_records == ()
    assert PdfReader(str(path)).metadata["/doiURL"] == "https://doi.org/10.1000/article"


def test_update_pdf_metadata_scans_isbn_for_crossref_whole_book(tmp_path, monkeypatch):
    path = tmp_path / "Book.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.add_metadata({"/doi": "10.1000/book"})
    with path.open("wb") as output:
        writer.write(output)

    book = BookPageMetadata(isbn_records=(IsbnRecord("978-1-032-73189-6", "hardcover"),))
    monkeypatch.setattr(pdf_module, "fetch_crossref_item", lambda doi: {"type": "monograph"})
    monkeypatch.setattr(pdf_module, "extract_book_metadata", lambda path, max_pages=20: book)

    extracted = update_pdf_metadata(path)

    assert extracted.isbn_hardcover == "978-1-032-73189-6"
    assert PdfReader(str(path)).metadata["/isbn_hardcover"] == "978-1-032-73189-6"


def test_write_pdf_metadata_records_book_formats_without_copyright_year(tmp_path):
    path = tmp_path / "Book.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    with path.open("wb") as output:
        writer.write(output)
    book = BookPageMetadata(
        isbn_records=(
            IsbnRecord("978-1-032-73189-6", "hardcover"),
            IsbnRecord("978-1-032-73186-5", "paperback"),
            IsbnRecord("978-1-003-42712-4", "ebook"),
            IsbnRecord("978-1-032-00000-0", "pdf"),
            IsbnRecord("978-1-032-00001-7", "epub"),
        ),
        copyright_year=2025,
    )

    write_pdf_metadata(path, book_metadata=book)

    metadata = PdfReader(str(path)).metadata
    assert metadata["/isbn_hardcover"] == "978-1-032-73189-6"
    assert metadata["/isbn_paperback"] == "978-1-032-73186-5"
    assert metadata["/isbn_ebook"] == "978-1-003-42712-4"
    assert metadata["/isbn_pdf"] == "978-1-032-00000-0"
    assert metadata["/isbn_epub"] == "978-1-032-00001-7"
    assert "/copyright_year" not in metadata


def test_extract_doi_prefers_metadata_doi_over_page_text(tmp_path, monkeypatch):
    path = tmp_path / "old-article.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.add_metadata({"/doi": "10.1515/LITY"})
    with path.open("wb") as output:
        writer.write(output)

    monkeypatch.setattr(
        pdf_module,
        "extract_doi_from_text",
        lambda reader, max_pages=3: (_ for _ in ()).throw(AssertionError("page DOI scan must be skipped")),
    )
    assert extract_doi(path) == "10.1515/LITY"
