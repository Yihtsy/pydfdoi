"""Batch filename prefixing based on Crossref article page order."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

from .crossref import fetch_crossref_item
from .pdf import extract_doi

PAGE_INFO_RE = re.compile(r"\((\d{4})\)[,]?\s*([^,]+)[,]\s*(\d+)[–-](\d+)")
PAGE_DASH = r"[\-–—\x96\x97]"
PP_PAGE_RE = re.compile(rf"\bpp?\.\s*(\d+)\s*{PAGE_DASH}\s*(\d+)", re.IGNORECASE)
NAMED_JOURNAL_PAGE_RE = re.compile(
    r"(?:Cognitive\s+Linguistics|Linguistic\s+Typology)[^\n]{0,100}?"
    rf"\(\s*(\d{{4}})\s*\)\s*,?\s*(\d+)\s*{PAGE_DASH}\s*(\d+)",
    re.IGNORECASE,
)
MODERN_DE_GRUYTER_PAGE_RE = re.compile(
    rf"(?:Cognitive\s+Linguistics|Linguistic\s+Typology)\s+(\d{{4}})\s*;\s*"
    rf"\d+\s*\([^)]*\)\s*:\s*(\d+)\s*{PAGE_DASH}\s*(\d+)",
    re.IGNORECASE,
)
MODERN_JQL_PAGE_RE = re.compile(
    rf"Journal\s+of\s+Quantitative\s+Linguistics\s*,?\s*(\d{{4}})\s+"
    rf"vol\.\s*\d+\s*,\s*no\.\s*[^,\n]+\s*,\s*(\d+)\s*{PAGE_DASH}\s*(\d+)",
    re.IGNORECASE,
)
NAMED_JOURNAL_SINGLE_PAGE_RE = re.compile(
    rf"(?:Cognitive\s+Linguistics|Linguistic\s+Typology)\s+\d+\s*{PAGE_DASH}\s*\d+\s+(\d+)\b",
    re.IGNORECASE,
)
HEADER_TEXT_LIMIT = 2000


@dataclass(frozen=True)
class PdfPagePrefixInfo:
    original_path: Path
    doi: str | None
    author: str
    year: str
    page_raw: str | None
    article_num: int


def extract_article_number(page: str | None) -> int:
    """Extract a sortable article/page number from Crossref's page field."""
    if not page:
        return 999999

    text = str(page).strip()
    if text.lower().startswith("e"):
        try:
            return int(text[1:])
        except (TypeError, ValueError):
            pass

    numbers = re.findall(r"\d+", text)
    if numbers:
        return int(numbers[0])
    return 999999


def _extract_text_page(path: Path, page_number: int | None) -> str | None:
    reader = PdfReader(str(path))
    if not reader.pages:
        return None
    if page_number is None:
        page_number = 0
    if page_number == -1:
        page_number = len(reader.pages) - 1
    if page_number < 0 or page_number >= len(reader.pages):
        return None
    try:
        return reader.pages[page_number].extract_text() or ""
    except Exception:
        return None


def extract_page_range_from_pdf(path: Path | str, *, page_number: int | None = 0) -> dict[str, str | None] | None:
    """Extract journal year/volume/page range from a PDF page using the old regex."""
    path = Path(path)
    text = _extract_text_page(path, page_number)
    if not text:
        return None
    header_text = text[:HEADER_TEXT_LIMIT]
    match = PAGE_INFO_RE.search(header_text)
    if match:
        year = match.group(1)
        middle_part = match.group(2).strip()
        first_page = match.group(3)
        last_page = match.group(4)
        if ":" in middle_part:
            volume, issue = [piece.strip() for piece in middle_part.split(":", 1)]
        else:
            volume = middle_part
            issue = None
    else:
        named_match = (
            MODERN_DE_GRUYTER_PAGE_RE.search(text)
            or MODERN_JQL_PAGE_RE.search(text)
            or NAMED_JOURNAL_PAGE_RE.search(header_text)
        )
        pp_match = PP_PAGE_RE.search(header_text)
        single_page_match = NAMED_JOURNAL_SINGLE_PAGE_RE.search(header_text)
        if named_match:
            year = named_match.group(1)
            first_page = named_match.group(2)
            last_page = named_match.group(3)
        elif single_page_match:
            year_match = re.search(r"\b((?:19|20)\d{2})\b", text[:500])
            year = year_match.group(1) if year_match else None
            first_page = single_page_match.group(1)
            last_page = single_page_match.group(1)
        elif pp_match:
            year_match = re.search(r"\b((?:19|20)\d{2})\b", text[:500])
            year = year_match.group(1) if year_match else None
            first_page = pp_match.group(1)
            last_page = pp_match.group(2)
        else:
            return None
        volume = None
        issue = None
    return {
        "year": year,
        "volume": volume,
        "issue": issue,
        "pages": f"{first_page}–{last_page}",
        "first_page": first_page,
        "last_page": last_page,
    }


def extract_info_from_pdf(path: Path | str, page_number: int | None = 0) -> dict[str, str | None] | None:
    """Compatibility alias for the original notebook helper name."""
    return extract_page_range_from_pdf(path, page_number=page_number)


def _author_label(item: dict) -> str:
    authors = item.get("author") or []
    if not authors:
        return "Unknown"
    first = authors[0].get("family") or authors[0].get("name") or "Unknown"
    if len(authors) == 1:
        return str(first)
    if len(authors) == 2:
        second = authors[1].get("family") or authors[1].get("name") or "Unknown"
        return f"{first} & {second}"
    return f"{first} et al."


def _year(item: dict) -> str:
    for key in ("created", "deposited", "published-print", "published-online", "indexed", "published", "issued"):
        parts = ((item.get(key) or {}).get("date-parts") or [])
        if parts and parts[0] and parts[0][0]:
            return str(parts[0][0])
    return "NoYear"


def extract_page_prefix_info(
    path: Path | str,
    *,
    max_pages: int = 20,
    page_number: int | None = None,
    forced_year: int | None = None,
) -> PdfPagePrefixInfo | None:
    """Extract DOI and a sortable page/article number for one PDF."""
    path = Path(path)
    pdf_info = extract_page_range_from_pdf(path, page_number=page_number)
    if pdf_info and pdf_info.get("pages"):
        page_text = pdf_info["pages"]
        article_num = extract_article_number(page_text)
        if article_num != 999999:
            stem = re.sub(r"^\d{2}_", "", path.stem)
            author = stem.split(str(pdf_info.get("year")), 1)[0].strip() if pdf_info.get("year") else stem
            print(f"   Using page from PDF: {page_text}")
            return PdfPagePrefixInfo(
                original_path=path,
                doi=None,
                author=author or "Unknown",
                year=str(forced_year or pdf_info.get("year") or "NoYear"),
                page_raw=page_text,
                article_num=article_num,
            )

    doi = extract_doi(path, max_pages=max_pages)
    if not doi:
        print("⚠️ Warning: Could not extract DOI, skipping")
        return None

    item = fetch_crossref_item(doi)
    if not item:
        print("⚠️ Warning: Could not fetch metadata, skipping")
        return None

    year = str(forced_year) if forced_year is not None else _year(item)
    if forced_year is not None:
        print(f"Forced year: {forced_year}")

    page = item.get("page")
    page_text = str(page) if page is not None else None
    article_num = extract_article_number(page_text)

    if not page_text or article_num == 999999:
        if pdf_info and pdf_info.get("pages"):
            print(f"   Using page from PDF: {pdf_info['pages']}")
            page_text = pdf_info["pages"]
            article_num = extract_article_number(page_text)

    return PdfPagePrefixInfo(
        original_path=path,
        doi=doi,
        author=_author_label(item),
        year=year,
        page_raw=page_text,
        article_num=article_num,
    )


def process_page_prefixes(
    pdf_paths: list[Path | str],
    *,
    max_pages: int = 20,
    page_number: int | None = None,
    forced_year: int | None = None,
    dry_run: bool = False,
) -> bool:
    """Sort PDFs by article page number and add 01_, 02_, ... prefixes."""
    paths = [Path(path) for path in pdf_paths]
    print(f"Processing {len(paths)} files...")
    print("-" * 60)

    file_info_list: list[PdfPagePrefixInfo] = []
    for index, path in enumerate(paths, 1):
        print(f"\n[{index}/{len(paths)}] Analyzing: {path.name}")
        info = extract_page_prefix_info(
            path,
            max_pages=max_pages,
            page_number=page_number,
            forced_year=forced_year,
        )
        if not info:
            continue
        file_info_list.append(info)
        print(f"   Author: {info.author}")
        print(f"   Year: {info.year}")
        print(f"   Page: {info.page_raw} (sort key: {info.article_num})")

    if not file_info_list:
        print("\nNo valid files to process.")
        return False

    file_info_list.sort(key=lambda info: info.article_num)

    print("\n" + "=" * 60)
    print(f"Sorted {len(file_info_list)} files by page number:")
    for index, info in enumerate(file_info_list, 1):
        print(f"  {index:02d}. Page {info.article_num} (raw: {info.page_raw}): {info.original_path.name}")

    print("\n" + "=" * 60)
    print("Adding sequential prefix to filenames...")

    success_count = 0
    fail_count = 0
    for index, info in enumerate(file_info_list, 1):
        prefix = f"{index:02d}_"
        original_path = info.original_path
        original_name = original_path.name

        if original_name.startswith(prefix):
            print(f"⚠️ Skip: {original_name} already has prefix '{prefix}'")
            success_count += 1
            continue

        new_path = original_path.with_name(prefix + original_name)
        if new_path.exists():
            print(f"❌ Failed: Target exists - {new_path.name}")
            fail_count += 1
            continue

        try:
            if not dry_run:
                original_path.rename(new_path)
            print(f"✅ {original_name} -> {new_path.name}")
            success_count += 1
        except Exception as exc:
            print(f"❌ Failed: {original_name} - {exc}")
            fail_count += 1

    print("\n" + "=" * 60)
    print(f"Done! Success: {success_count}, Failed: {fail_count}")
    return success_count > 0
