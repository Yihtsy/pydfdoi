"""PDF page-label alignment helpers for journal articles."""

from __future__ import annotations

import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pikepdf
from pypdf import PdfReader

from .crossref import fetch_crossref_item
from .pdf import extract_doi

ExtraPlacement = Literal["front", "back", "split"]

JOURNAL_WORK_TYPES = frozenset({"journal-article", "journal-issue", "journal-volume"})

PAGE_RANGE_RE = re.compile(r"^\s*([A-Za-z]*)(\d+)\s*[-–—]\s*([A-Za-z]*)(\d+)\s*$")
SINGLE_PAGE_RE = re.compile(r"^\s*([A-Za-z]*)(\d+)\s*$")


@dataclass(frozen=True)
class ArticlePageRange:
    first_label: str
    last_label: str | None = None
    first_number: int | None = None
    last_number: int | None = None
    prefix: str = ""

    @property
    def page_count(self) -> int | None:
        if self.first_number is None or self.last_number is None:
            return None
        return self.last_number - self.first_number + 1


@dataclass(frozen=True)
class PageLabelPlan:
    pdf_page_count: int
    article_start_index: int
    article_page_count: int
    article_start_number: int | None
    article_prefix: str
    front_extra_pages: int = 0
    back_extra_pages: int = 0
    skipped_label_prefix: str = "skip-"
    source: str = "crossref-page"


def parse_crossref_page_range(value: str | None) -> ArticlePageRange | None:
    """Parse Crossref's `page` value into an article page range."""
    if not value:
        return None
    text = value.strip()

    match = PAGE_RANGE_RE.match(text)
    if match:
        first_prefix, first_number_text, last_prefix, last_number_text = match.groups()
        first_number = int(first_number_text)
        last_number = int(last_number_text)

        if last_number < first_number:
            base = 10 ** len(last_number_text)
            last_number = (first_number // base) * base + last_number
            if last_number < first_number:
                last_number += base

        prefix = first_prefix or last_prefix
        return ArticlePageRange(
            first_label=f"{first_prefix}{first_number_text}",
            last_label=f"{last_prefix}{last_number_text}",
            first_number=first_number,
            last_number=last_number,
            prefix=prefix,
        )

    match = SINGLE_PAGE_RE.match(text)
    if match:
        prefix, number_text = match.groups()
        number = int(number_text)
        return ArticlePageRange(
            first_label=text,
            last_label=text,
            first_number=number,
            last_number=number,
            prefix=prefix,
        )

    return ArticlePageRange(first_label=text, prefix=text)


def _split_extra_pages(extra_pages: int, placement: ExtraPlacement) -> tuple[int, int]:
    if extra_pages <= 0:
        return 0, 0
    if placement == "front":
        return extra_pages, 0
    if placement == "back":
        return 0, extra_pages
    if placement == "split":
        front = (extra_pages + 1) // 2
        return front, extra_pages - front
    raise ValueError(f"Unsupported extra page placement: {placement}")


def build_page_label_plan(
    *,
    pdf_page_count: int,
    article_range: ArticlePageRange,
    extra_placement: ExtraPlacement = "front",
    skipped_label_prefix: str = "skip-",
    article_number: str | None = None,
) -> PageLabelPlan:
    """Build a page-label plan from Crossref page metadata and PDF length."""
    article_page_count = article_range.page_count
    source = "crossref-page"

    if article_page_count is None:
        article_page_count = pdf_page_count
        source = "crossref-article-number" if article_number else "crossref-page-label"

    extra_pages = max(pdf_page_count - article_page_count, 0)
    front_extra, back_extra = _split_extra_pages(extra_pages, extra_placement)
    article_page_count = min(article_page_count, max(pdf_page_count - front_extra - back_extra, 0))

    article_prefix = article_range.prefix
    article_start_number = article_range.first_number
    if article_number and article_range.page_count is None:
        article_prefix = f"{article_number}-"
        article_start_number = 1

    return PageLabelPlan(
        pdf_page_count=pdf_page_count,
        article_start_index=front_extra,
        article_page_count=article_page_count,
        article_start_number=article_start_number,
        article_prefix=article_prefix,
        front_extra_pages=front_extra,
        back_extra_pages=back_extra,
        skipped_label_prefix=skipped_label_prefix,
        source=source,
    )


def _write_with_page_label_plan(path: Path, plan: PageLabelPlan, *, dry_run: bool) -> None:
    if dry_run:
        return

    nums = pikepdf.Array()

    if plan.front_extra_pages:
        nums.extend(
            [
                0,
                pikepdf.Dictionary(
                    {
                        "/S": pikepdf.Name("/D"),
                        "/P": plan.skipped_label_prefix,
                        "/St": 1,
                    }
                ),
            ]
        )

    article_first = plan.article_start_index
    article_last = article_first + plan.article_page_count - 1
    if plan.article_page_count:
        if plan.article_start_number is None:
            label = pikepdf.Dictionary({"/P": plan.article_prefix})
        else:
            label = pikepdf.Dictionary(
                {
                    "/S": pikepdf.Name("/D"),
                    "/P": plan.article_prefix,
                    "/St": plan.article_start_number,
                }
            )
        nums.extend([article_first, label])

    if plan.back_extra_pages:
        back_first = article_last + 1
        nums.extend(
            [
                back_first,
                pikepdf.Dictionary(
                    {
                        "/S": pikepdf.Name("/D"),
                        "/P": plan.skipped_label_prefix,
                        "/St": plan.front_extra_pages + 1,
                    }
                ),
            ]
        )

    fd, tmp_name = tempfile.mkstemp(prefix=path.stem + ".", suffix=".pdf", dir=str(path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with pikepdf.Pdf.open(path) as pdf:
            pdf.Root.PageLabels = pikepdf.Dictionary({"/Nums": nums})
            pdf.save(tmp_path)
        shutil.move(str(tmp_path), str(path))
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def align_journal_article_page_labels(
    path: Path | str,
    *,
    doi: str | None = None,
    crossref_item: dict | None = None,
    max_pages: int = 3,
    extra_placement: ExtraPlacement = "front",
    skipped_label_prefix: str = "skip-",
    dry_run: bool = False,
) -> PageLabelPlan | None:
    """Align PDF page labels with Crossref page metadata for a journal article."""
    path = Path(path)
    doi = doi or extract_doi(path, max_pages=max_pages)
    if not doi and crossref_item is None:
        return None

    item = crossref_item or fetch_crossref_item(doi)  # type: ignore[arg-type]
    if not item:
        return None
    if item.get("type") not in JOURNAL_WORK_TYPES:
        return None

    article_range = parse_crossref_page_range(item.get("page"))
    article_number = item.get("article-number")
    if article_range is None and article_number:
        article_range = ArticlePageRange(first_label=str(article_number), prefix=str(article_number))
    if article_range is None:
        return None

    reader = PdfReader(str(path))
    plan = build_page_label_plan(
        pdf_page_count=len(reader.pages),
        article_range=article_range,
        extra_placement=extra_placement,
        skipped_label_prefix=skipped_label_prefix,
        article_number=str(article_number) if article_number else None,
    )
    _write_with_page_label_plan(path, plan, dry_run=dry_run)
    return plan
