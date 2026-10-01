"""High-level PDF processing workflow."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .citation import build_citation_filename, unique_path
from .crossref import fetch_crossref_item
from .page_labels import ExtraPlacement, align_journal_article_page_labels
from .pdf import capture_and_write_doi_metadata, extract_doi, write_pdf_metadata


@dataclass
class PdfResult:
    path: Path
    ok: bool
    doi: str | None = None
    renamed_to: Path | None = None
    error: str | None = None


def rename_by_citation(path: Path | str, doi: str, *, dry_run: bool = False) -> Path:
    path = Path(path)
    item = fetch_crossref_item(doi)
    if not item:
        raise RuntimeError(f"Crossref has no record for DOI {doi}")
    target = unique_path(path.with_name(build_citation_filename(item, extension=path.suffix)))
    if target != path and not dry_run:
        path.rename(target)
    return target


def process_pdf_metadata_only(path: Path | str, *, max_pages: int = 3, dry_run: bool = False) -> PdfResult:
    """Extract DOI and write DOI metadata without renaming the PDF."""
    path = Path(path)
    try:
        path = path.resolve()
        if path.suffix.lower() != ".pdf":
            return PdfResult(path=path, ok=False, error="Not a PDF file")
        if not path.exists():
            return PdfResult(path=path, ok=False, error="File does not exist")

        doi = capture_and_write_doi_metadata(path, max_pages=max_pages, dry_run=dry_run)
        if not doi:
            return PdfResult(path=path, ok=False, error="DOI not found")
        print(f"[Metadata] {path.name}: /doi, /doiURL, /Title, and first-page view updated")
        return PdfResult(path=path, ok=True, doi=doi)
    except Exception as exc:
        return PdfResult(path=path, ok=False, error=str(exc))


def process_journal_page_labels(
    path: Path | str,
    *,
    max_pages: int = 3,
    extra_placement: ExtraPlacement = "front",
    skipped_label_prefix: str = "skip-",
    dry_run: bool = False,
) -> PdfResult:
    """Align PDF page labels with Crossref journal article page metadata."""
    path = Path(path)
    try:
        path = path.resolve()
        if path.suffix.lower() != ".pdf":
            return PdfResult(path=path, ok=False, error="Not a PDF file")
        if not path.exists():
            return PdfResult(path=path, ok=False, error="File does not exist")

        doi = extract_doi(path, max_pages=max_pages)
        if not doi:
            return PdfResult(path=path, ok=False, error="DOI not found")

        plan = align_journal_article_page_labels(
            path,
            doi=doi,
            max_pages=max_pages,
            extra_placement=extra_placement,
            skipped_label_prefix=skipped_label_prefix,
            dry_run=dry_run,
        )
        if not plan:
            return PdfResult(path=path, ok=False, doi=doi, error="Crossref page metadata not found")

        print(
            f"[Page labels] {path.name}: article starts at PDF page {plan.article_start_index + 1}, "
            f"front extras: {plan.front_extra_pages}, back extras: {plan.back_extra_pages}"
        )
        return PdfResult(path=path, ok=True, doi=doi)
    except Exception as exc:
        return PdfResult(path=path, ok=False, error=str(exc))


def process_pdf(path: Path | str, *, rename: bool, max_pages: int, dry_run: bool) -> PdfResult:
    path = Path(path)
    try:
        path = path.resolve()
        if path.suffix.lower() != ".pdf":
            return PdfResult(path=path, ok=False, error="Not a PDF file")
        if not path.exists():
            return PdfResult(path=path, ok=False, error="File does not exist")

        doi = extract_doi(path, max_pages=max_pages)
        if not doi:
            return PdfResult(path=path, ok=False, error="DOI not found")

        print(f"[DOI] {path.name}: {doi}")
        write_pdf_metadata(path, doi, title_from_filename=not rename, dry_run=dry_run)

        renamed_to = None
        if rename:
            renamed_to = rename_by_citation(path, doi, dry_run=dry_run)
            if renamed_to != path:
                print(f"[Renamed] {path.name} -> {renamed_to.name}")
            else:
                print(f"[Skipped] {path.name}: name already matches")
        else:
            print(f"[Metadata] {path.name}: /doi and /doiURL updated")

        return PdfResult(path=path, ok=True, doi=doi, renamed_to=renamed_to)
    except Exception as exc:
        return PdfResult(path=path, ok=False, error=str(exc))
