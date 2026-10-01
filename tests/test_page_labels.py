from pypdf import PdfReader, PdfWriter

from pydfdoi.page_labels import (
    ArticlePageRange,
    align_journal_article_page_labels,
    build_page_label_plan,
    parse_crossref_page_range,
)


def _blank_pdf(path, pages):
    writer = PdfWriter()
    for _ in range(pages):
        writer.add_blank_page(width=72, height=72)
    with path.open("wb") as output:
        writer.write(output)


def test_parse_crossref_page_range_expands_short_end_page():
    parsed = parse_crossref_page_range("123-30")

    assert parsed is not None
    assert parsed.first_number == 123
    assert parsed.last_number == 130
    assert parsed.page_count == 8


def test_build_page_label_plan_marks_extra_front_page():
    plan = build_page_label_plan(
        pdf_page_count=9,
        article_range=ArticlePageRange("123", "130", 123, 130),
        extra_placement="front",
    )

    assert plan.front_extra_pages == 1
    assert plan.back_extra_pages == 0
    assert plan.article_start_index == 1
    assert plan.article_page_count == 8
    assert plan.article_start_number == 123


def test_align_journal_article_page_labels_writes_skip_and_article_labels(tmp_path):
    path = tmp_path / "article.pdf"
    _blank_pdf(path, 4)

    plan = align_journal_article_page_labels(
        path,
        crossref_item={"page": "10-12", "type": "journal-article"},
        extra_placement="front",
    )

    reader = PdfReader(str(path))
    assert plan is not None
    assert plan.front_extra_pages == 1
    assert reader.page_labels == ["skip-1", "10", "11", "12"]


def test_align_journal_article_page_labels_uses_article_number_when_pages_absent(tmp_path):
    path = tmp_path / "article-number.pdf"
    _blank_pdf(path, 2)

    plan = align_journal_article_page_labels(
        path,
        crossref_item={"article-number": "e12345", "type": "journal-article"},
    )

    reader = PdfReader(str(path))
    assert plan is not None
    assert plan.source == "crossref-article-number"
    assert reader.page_labels == ["e12345-1", "e12345-2"]


def test_align_journal_article_page_labels_rejects_books(tmp_path):
    path = tmp_path / "book.pdf"
    _blank_pdf(path, 2)

    plan = align_journal_article_page_labels(
        path,
        crossref_item={"page": "10-11", "type": "book"},
    )

    reader = PdfReader(str(path))
    assert plan is None
    assert reader.page_labels == ["1", "2"]
