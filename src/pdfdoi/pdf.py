"""PDF DOI extraction and metadata writing."""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

import pikepdf
from pypdf import PdfReader

from .doi import find_doi, normalize_doi


def extract_doi_from_metadata(reader: PdfReader) -> str | None:
    metadata = reader.metadata or {}
    for key, value in metadata.items():
        if key.lower() not in {"/doi", "doi", "/doiurl", "doiurl"}:
            continue
        candidate = str(value)
        if "doi.org/" in candidate.lower():
            return normalize_doi(candidate)
        doi = find_doi(candidate)
        if doi:
            return doi
    return None


def extract_doi_from_text(reader: PdfReader, max_pages: int = 3) -> str | None:
    page_count = min(len(reader.pages), max_pages)
    for index in range(page_count):
        try:
            text = reader.pages[index].extract_text() or ""
        except Exception:
            continue
        doi = find_doi(text)
        if doi:
            return doi
    return None


def extract_doi(path: Path | str, max_pages: int = 3) -> str | None:
    reader = PdfReader(str(path))
    return extract_doi_from_metadata(reader) or extract_doi_from_text(reader, max_pages=max_pages)


def count_pdf_pages(path: Path | str) -> int:
    """Return the number of pages in a PDF."""
    reader = PdfReader(str(path))
    return len(reader.pages)


def write_pdf_metadata(
    path: Path | str,
    doi: str,
    *,
    open_first_page: bool = True,
    display_filename_in_titlebar: bool = True,
    title: str | None = None,
    title_from_filename: bool = False,
    dry_run: bool = False,
) -> None:
    """Write DOI fields and viewer preferences back to a PDF file."""
    if dry_run:
        return

    path = Path(path)
    fd, tmp_name = tempfile.mkstemp(prefix=path.stem + ".", suffix=".pdf", dir=str(path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with pikepdf.Pdf.open(path) as pdf:
            pdf.docinfo["/doi"] = doi
            pdf.docinfo["/doiURL"] = f"https://doi.org/{doi}"
            if title is not None:
                pdf.docinfo["/Title"] = title
            elif title_from_filename:
                pdf.docinfo["/Title"] = path.stem

            if open_first_page and len(pdf.pages):
                pdf.Root.OpenAction = pikepdf.Array([pdf.pages[0].obj, pikepdf.Name("/Fit")])

            if "/ViewerPreferences" not in pdf.Root:
                pdf.Root.ViewerPreferences = pikepdf.Dictionary()
            # False asks PDF viewers to show the file name, not the PDF Title metadata.
            pdf.Root.ViewerPreferences.DisplayDocTitle = not display_filename_in_titlebar

            pdf.save(tmp_path)
        shutil.move(str(tmp_path), str(path))
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def capture_and_write_doi_metadata(
    path: Path | str,
    *,
    max_pages: int = 3,
    title_from_filename: bool = True,
    open_first_page: bool = True,
    display_filename_in_titlebar: bool = True,
    dry_run: bool = False,
) -> str | None:
    """Extract a DOI from a PDF and write DOI-focused PDF metadata.

    This function does not query Crossref and does not rename the file. It only
    captures the DOI from existing PDF metadata/text, writes `/doi` and
    `/doiURL`, optionally sets `/Title` to the file stem, and points the viewer
    to the first page.
    """
    path = Path(path)
    doi = extract_doi(path, max_pages=max_pages)
    if not doi:
        return None
    write_pdf_metadata(
        path,
        doi,
        open_first_page=open_first_page,
        display_filename_in_titlebar=display_filename_in_titlebar,
        title_from_filename=title_from_filename,
        dry_run=dry_run,
    )
    return doi
