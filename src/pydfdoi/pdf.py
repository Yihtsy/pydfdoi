"""PDF DOI extraction and metadata writing."""

from __future__ import annotations

import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pikepdf
from pypdf import PdfReader

from .book import BookPageMetadata, IsbnRecord, extract_book_metadata
from .crossref import fetch_crossref_item, is_whole_book_type
from .doi import find_doi, normalize_doi


@dataclass(frozen=True)
class PdfExtractedMetadata:
    """Metadata read directly from PDF metadata and page text."""

    doi: str | None = None
    book: BookPageMetadata = BookPageMetadata()

    @property
    def isbn_records(self) -> tuple[IsbnRecord, ...]:
        return self.book.isbn_records

    @property
    def isbn_hardcover(self) -> str | None:
        return self.book.isbn_hardcover

    @property
    def isbn_paperback(self) -> str | None:
        return self.book.isbn_paperback

    @property
    def isbn_ebook(self) -> str | None:
        return self.book.isbn_ebook

    @property
    def isbn_pdf(self) -> str | None:
        return self.book.isbn_pdf

    @property
    def isbn_epub(self) -> str | None:
        return self.book.isbn_epub

    @property
    def copyright_year(self) -> int | None:
        return self.book.copyright_year

    @property
    def found(self) -> bool:
        return bool(self.doi or self.isbn_records or self.copyright_year)


DEFAULT_OWNER_TARGET_DIRECTORY = Path(r"D:\临时发书")


def choose_available_owner_target(source: Path | str, target_directory: Path | str) -> Path:
    """Return the original filename or the next ``_N`` collision filename."""
    source = Path(source)
    target_directory = Path(target_directory)
    candidate = target_directory / source.name
    counter = 1
    while candidate.exists():
        candidate = target_directory / f"{source.stem}_{counter}{source.suffix}"
        counter += 1
    return candidate


def copy_pdf_with_owner(
    source: Path | str,
    target_directory: Path | str = DEFAULT_OWNER_TARGET_DIRECTORY,
    owner_name: str = "",
    *,
    dry_run: bool = False,
) -> Path:
    """Copy a PDF and write ``/Owner`` to the copied file only."""
    source = Path(source)
    target_directory = Path(target_directory)
    owner_name = owner_name.strip()
    if source.suffix.lower() != ".pdf":
        raise RuntimeError("Not a PDF file")
    if not source.exists():
        raise RuntimeError("File does not exist")
    if not owner_name:
        raise RuntimeError("Owner name is empty")

    target = choose_available_owner_target(source, target_directory)
    if dry_run:
        return target

    target_directory.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    try:
        with pikepdf.open(target, allow_overwriting_input=True) as pdf:
            pdf.docinfo["/Owner"] = owner_name
            pdf.save()
    except Exception:
        target.unlink(missing_ok=True)
        raise
    return target


def prompt_owner_name() -> str | None:
    """Show the original-style topmost Owner prompt and return its value."""
    import tkinter as tk
    from tkinter import simpledialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        value = simpledialog.askstring(
            title="输入Owner名称",
            prompt="请输入Owner名称:",
            parent=root,
        )
    finally:
        root.destroy()
    return value.strip() if value and value.strip() else None

def extract_doi_from_metadata(reader: PdfReader) -> str | None:
    """Read DOI metadata with /doi taking precedence over doiURL."""
    metadata = reader.metadata or {}
    values: dict[str, str] = {}
    for key, value in metadata.items():
        normalized_key = str(key).lstrip("/").casefold()
        if normalized_key in {"doi", "doiurl"}:
            values.setdefault(normalized_key, str(value))

    for field in ("doi", "doiurl"):
        candidate = values.get(field)
        if not candidate:
            continue
        doi = normalize_doi(candidate) if "doi.org/" in candidate.casefold() else find_doi(candidate)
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
    metadata_doi = extract_doi_from_metadata(reader)
    if metadata_doi:
        return metadata_doi
    return extract_doi_from_text(reader, max_pages=max_pages)

def extract_pdf_metadata(path: Path | str, max_pages: int = 20) -> PdfExtractedMetadata:
    """Extract DOI and Crossref-gated complete-book metadata from a PDF."""
    path = Path(path)
    doi = extract_doi(path, max_pages=max_pages)
    book = BookPageMetadata()
    if doi:
        try:
            item = fetch_crossref_item(doi)
        except Exception:
            item = None
        if item and is_whole_book_type(item.get("type")):
            book = extract_book_metadata(path, max_pages=max_pages)
    return PdfExtractedMetadata(doi=doi, book=book)


def count_pdf_pages(path: Path | str) -> int:
    """Return the number of pages in a PDF."""
    reader = PdfReader(str(path))
    return len(reader.pages)


def write_pdf_metadata(
    path: Path | str,
    doi: str | None = None,
    *,
    book_metadata: BookPageMetadata | None = None,
    open_first_page: bool = True,
    display_filename_in_titlebar: bool = True,
    title: str | None = None,
    title_from_filename: bool = False,
    dry_run: bool = False,
) -> None:
    """Write extracted DOI/book fields and viewer preferences to a PDF."""
    if dry_run:
        return

    path = Path(path)
    fd, tmp_name = tempfile.mkstemp(prefix=path.stem + ".", suffix=".pdf", dir=str(path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with pikepdf.Pdf.open(path) as pdf:
            if doi:
                pdf.docinfo["/doi"] = doi
                pdf.docinfo["/doiURL"] = f"https://doi.org/{doi}"
            if book_metadata:
                book_fields = {
                    "/isbn_hardcover": book_metadata.isbn_hardcover,
                    "/isbn_paperback": book_metadata.isbn_paperback,
                    "/isbn_ebook": book_metadata.isbn_ebook,
                    "/isbn_pdf": book_metadata.isbn_pdf,
                    "/isbn_epub": book_metadata.isbn_epub,
                }
                for key, value in book_fields.items():
                    if value:
                        pdf.docinfo[key] = value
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


def update_pdf_metadata(
    path: Path | str,
    *,
    max_pages: int = 20,
    title_from_filename: bool = True,
    open_first_page: bool = True,
    display_filename_in_titlebar: bool = True,
    dry_run: bool = False,
) -> PdfExtractedMetadata:
    """Write DOI metadata and ISBN fields for Crossref-confirmed whole books."""
    path = Path(path)
    extracted = extract_pdf_metadata(path, max_pages=max_pages)
    if extracted.found:
        write_pdf_metadata(
            path,
            extracted.doi,
            book_metadata=extracted.book,
            open_first_page=open_first_page,
            display_filename_in_titlebar=display_filename_in_titlebar,
            title_from_filename=title_from_filename,
            dry_run=dry_run,
        )
    return extracted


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
