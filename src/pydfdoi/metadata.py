"""DOI metadata capture for journal articles and books."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .book import IsbnRecord, extract_book_metadata
from .crossref import fetch_crossref_item, is_whole_book_type
from .pdf import count_pdf_pages, extract_doi
from .publishers import PublisherInfo, publisher_for_doi, publisher_for_name

JOURNAL_TYPES = frozenset({"journal-article", "journal-issue", "journal-volume"})
BOOK_TYPES = frozenset({"book", "book-chapter", "book-part", "book-section", "edited-book", "monograph", "reference-book"})
ARTICLE_PAGE_LIMIT = 80
BOOK_MAX_PAGES = 20


@dataclass
class DoiMetadata:
    doi: str
    source_path: Path
    requested_kind: str
    inferred_kind: str | None = None
    classification_source: str | None = None
    page_count: int | None = None
    work_type: str | None = None
    title: str | None = None
    publisher: str | None = None
    publisher_abbreviation: str | None = None
    publisher_doi_prefixes: tuple[str, ...] = ()
    isbn_records: tuple[IsbnRecord, ...] = ()
    isbn_hardcover: str | None = None
    isbn_paperback: str | None = None
    isbn_ebook: str | None = None
    isbn_pdf: str | None = None
    isbn_epub: str | None = None
    copyright_year: int | None = None
    crossref_item: dict | None = field(default=None, repr=False)


def _first_text(value: object) -> str | None:
    if isinstance(value, list) and value:
        return str(value[0])
    if isinstance(value, str):
        return value
    return None


def _publisher_hint(doi: str, item: dict | None) -> PublisherInfo | None:
    if item:
        matched = publisher_for_name(item.get("publisher"))
        if matched:
            return matched
    return publisher_for_doi(doi)


def classify_by_page_count(page_count: int | None, *, article_page_limit: int = ARTICLE_PAGE_LIMIT) -> str | None:
    """Guess whether a PDF is article-like or book-like from its page count."""
    if page_count is None:
        return None
    return "journal" if page_count <= article_page_limit else "book"


def classify_crossref_type(work_type: str | None) -> str | None:
    """Map a Crossref work type to the package's journal/book categories."""
    if work_type in JOURNAL_TYPES:
        return "journal"
    if work_type in BOOK_TYPES:
        return "book"
    return None


def _safe_page_count(path: Path) -> int | None:
    try:
        return count_pdf_pages(path)
    except Exception:
        return None


def _capture(
    path: Path | str,
    *,
    requested_kind: str,
    allowed_types: frozenset[str] | None,
    max_pages: int,
    query_crossref: bool,
    use_page_guess: bool,
    article_page_limit: int,
    strict_type: bool,
) -> DoiMetadata | None:
    source_path = Path(path)
    page_count = _safe_page_count(source_path) if use_page_guess else None
    page_kind = classify_by_page_count(page_count, article_page_limit=article_page_limit)
    doi = extract_doi(source_path, max_pages=max_pages)
    if not doi:
        return None

    item = fetch_crossref_item(doi) if query_crossref else None
    work_type = item.get("type") if item else None
    crossref_kind = classify_crossref_type(work_type)
    inferred_kind = crossref_kind or page_kind
    classification_source = "crossref" if crossref_kind else ("page-count" if page_kind else None)
    if allowed_types and work_type and work_type not in allowed_types:
        if strict_type or crossref_kind is not None or page_kind != requested_kind:
            return None

    publisher = _publisher_hint(doi, item)
    book_metadata = None
    if item and is_whole_book_type(work_type):
        try:
            book_metadata = extract_book_metadata(source_path, max_pages=max_pages)
        except Exception:
            # DOI capture should still succeed for encrypted, malformed, or
            # image-only front matter.
            book_metadata = None
    return DoiMetadata(
        doi=doi,
        source_path=source_path,
        requested_kind=requested_kind,
        inferred_kind=inferred_kind,
        classification_source=classification_source,
        page_count=page_count,
        work_type=work_type,
        title=_first_text(item.get("title")) if item else None,
        publisher=item.get("publisher") if item else (publisher.name if publisher else None),
        publisher_abbreviation=publisher.abbreviation if publisher else None,
        publisher_doi_prefixes=publisher.doi_prefixes if publisher else (),
        isbn_records=book_metadata.isbn_records if book_metadata else (),
        isbn_hardcover=book_metadata.isbn_hardcover if book_metadata else None,
        isbn_paperback=book_metadata.isbn_paperback if book_metadata else None,
        isbn_ebook=book_metadata.isbn_ebook if book_metadata else None,
        isbn_pdf=book_metadata.isbn_pdf if book_metadata else None,
        isbn_epub=book_metadata.isbn_epub if book_metadata else None,
        copyright_year=book_metadata.copyright_year if book_metadata else None,
        crossref_item=item,
    )


def extract_journal_doi_metadata(
    path: Path | str, *, max_pages: int = 3, query_crossref: bool = True
) -> DoiMetadata | None:
    """Extract PDF data and optionally enrich a journal work from Crossref."""
    return _capture(
        path,
        requested_kind="journal",
        allowed_types=JOURNAL_TYPES,
        max_pages=max_pages,
        query_crossref=query_crossref,
        use_page_guess=False,
        article_page_limit=ARTICLE_PAGE_LIMIT,
        strict_type=True,
    )


def extract_book_doi_metadata(
    path: Path | str,
    *,
    max_pages: int = BOOK_MAX_PAGES,
    query_crossref: bool = True,
    article_page_limit: int = ARTICLE_PAGE_LIMIT,
    strict_type: bool = False,
) -> DoiMetadata | None:
    """Extract PDF data and optionally enrich a book work from Crossref.

    Books often place DOI information after the cover and title pages, so this
    function scans more pages than the journal helper by default. ISBN pages
    are scanned only after Crossref identifies the DOI as a complete book.
    When `strict_type` is false, an unknown Crossref type can still be returned
    as book-like from the page-count heuristic, but ISBN extraction is skipped.
    """
    return _capture(
        path,
        requested_kind="book",
        allowed_types=BOOK_TYPES,
        max_pages=max_pages,
        query_crossref=query_crossref,
        use_page_guess=True,
        article_page_limit=article_page_limit,
        strict_type=strict_type,
    )


def extract_doi_metadata(
    path: Path | str,
    *,
    max_pages: int = 3,
    query_crossref: bool = True,
    use_page_guess: bool = True,
    article_page_limit: int = ARTICLE_PAGE_LIMIT,
) -> DoiMetadata | None:
    """Extract DOI metadata and infer whether the work is article-like or book-like.

    The general classifier first makes a coarse page-count guess when enabled:
    PDFs with `article_page_limit` pages or fewer are treated as journal-like,
    and longer PDFs are treated as book-like. If Crossref is queried and returns
    a known work type, the Crossref type overrides that page-count guess.
    """
    return _capture(
        path,
        requested_kind="any",
        allowed_types=None,
        max_pages=max_pages,
        query_crossref=query_crossref,
        use_page_guess=use_page_guess,
        article_page_limit=article_page_limit,
        strict_type=False,
    )


# Compatibility aliases for callers using pydfdoi <= 0.1.2. New code should
# use the consistently named extract_* functions above.
def capture_journal_doi(path: Path | str, *, max_pages: int = 3, query_crossref: bool = True) -> DoiMetadata | None:
    return extract_journal_doi_metadata(path, max_pages=max_pages, query_crossref=query_crossref)


def capture_book_doi(
    path: Path | str,
    *,
    max_pages: int = BOOK_MAX_PAGES,
    query_crossref: bool = True,
    article_page_limit: int = ARTICLE_PAGE_LIMIT,
    strict_type: bool = False,
) -> DoiMetadata | None:
    return extract_book_doi_metadata(
        path,
        max_pages=max_pages,
        query_crossref=query_crossref,
        article_page_limit=article_page_limit,
        strict_type=strict_type,
    )


def capture_doi_metadata(
    path: Path | str,
    *,
    max_pages: int = 3,
    query_crossref: bool = True,
    use_page_guess: bool = True,
    article_page_limit: int = ARTICLE_PAGE_LIMIT,
) -> DoiMetadata | None:
    return extract_doi_metadata(
        path,
        max_pages=max_pages,
        query_crossref=query_crossref,
        use_page_guess=use_page_guess,
        article_page_limit=article_page_limit,
    )
