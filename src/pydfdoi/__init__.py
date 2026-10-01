"""Tools for DOI-aware PDF metadata and citation-based PDF renaming."""

__version__ = "0.1.1"

from .citation import build_citation_filename, clean_filename_piece
from .crossref import fetch_crossref_item
from .doi import normalize_doi
from .metadata import (
    DoiMetadata,
    capture_book_doi,
    capture_doi_metadata,
    capture_journal_doi,
    classify_by_page_count,
    classify_crossref_type,
)
from .page_labels import (
    ArticlePageRange,
    PageLabelPlan,
    align_journal_article_page_labels,
    build_page_label_plan,
    parse_crossref_page_range,
)
from .pdf import capture_and_write_doi_metadata, count_pdf_pages, extract_doi, write_pdf_metadata
from .processing import PdfResult, process_journal_page_labels, process_pdf, process_pdf_metadata_only, rename_by_citation
from .publishers import PUBLISHERS, PublisherInfo, publisher_for_doi, publisher_for_name

__all__ = [
    "PdfResult",
    "DoiMetadata",
    "PUBLISHERS",
    "ArticlePageRange",
    "PageLabelPlan",
    "PublisherInfo",
    "__version__",
    "build_citation_filename",
    "build_page_label_plan",
    "capture_and_write_doi_metadata",
    "capture_book_doi",
    "capture_doi_metadata",
    "capture_journal_doi",
    "classify_by_page_count",
    "classify_crossref_type",
    "clean_filename_piece",
    "count_pdf_pages",
    "extract_doi",
    "fetch_crossref_item",
    "align_journal_article_page_labels",
    "normalize_doi",
    "parse_crossref_page_range",
    "process_pdf",
    "process_journal_page_labels",
    "process_pdf_metadata_only",
    "publisher_for_doi",
    "publisher_for_name",
    "rename_by_citation",
    "write_pdf_metadata",
]
