from pypdf import PdfReader, PdfWriter

from pydfdoi.page_labels import (
    ArticlePageRange,
    align_journal_article_page_labels,
    build_page_label_plan,
    labels_for_plan,
    parse_crossref_page_range,
    update_pdf_page_labels_from_crossref,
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


def test_labels_for_plan_matches_visible_labels():
    plan = build_page_label_plan(
        pdf_page_count=4,
        article_range=ArticlePageRange("10", "12", 10, 12),
        extra_placement="front",
    )

    assert labels_for_plan(plan) == ["cover page", "10", "11", "12"]


def test_align_journal_article_page_labels_writes_cover_and_article_labels(tmp_path):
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
    assert reader.page_labels == ["cover page", "10", "11", "12"]


def test_labels_for_plan_names_multiple_frontmatter_pages():
    plan = build_page_label_plan(
        pdf_page_count=5,
        article_range=ArticlePageRange("10", "12", 10, 12),
        extra_placement="front",
    )

    assert labels_for_plan(plan) == ["Frontmatter-1", "Frontmatter-2", "10", "11", "12"]


def test_labels_for_plan_names_single_endmatter_page():
    plan = build_page_label_plan(
        pdf_page_count=4,
        article_range=ArticlePageRange("10", "12", 10, 12),
        extra_placement="back",
    )

    assert labels_for_plan(plan) == ["10", "11", "12", "Endmatter"]


def test_legacy_skipped_label_prefix_remains_available():
    plan = build_page_label_plan(
        pdf_page_count=4,
        article_range=ArticlePageRange("10", "12", 10, 12),
        extra_placement="front",
        skipped_label_prefix="legacy-",
    )

    assert labels_for_plan(plan) == ["legacy-1", "10", "11", "12"]


def test_align_journal_article_page_labels_skips_when_already_aligned(tmp_path, monkeypatch):
    path = tmp_path / "already-aligned.pdf"
    _blank_pdf(path, 2)
    called = False

    def fake_write(*args, **kwargs):
        nonlocal called
        called = True

    monkeypatch.setattr("pydfdoi.page_labels._write_with_page_label_plan", fake_write)

    plan = align_journal_article_page_labels(
        path,
        crossref_item={"page": "1-2", "type": "journal-article"},
    )

    reader = PdfReader(str(path))
    assert plan is not None
    assert plan.already_aligned is True
    assert called is False
    assert reader.page_labels == ["1", "2"]


def test_align_journal_article_page_labels_skips_article_number_when_pages_absent(tmp_path):
    path = tmp_path / "article-number.pdf"
    _blank_pdf(path, 2)

    plan = align_journal_article_page_labels(
        path,
        crossref_item={"article-number": "e12345", "type": "journal-article"},
    )

    reader = PdfReader(str(path))
    assert plan is None
    assert reader.page_labels == ["1", "2"]


def test_align_journal_article_page_labels_skips_single_page_metadata(tmp_path):
    path = tmp_path / "single-page-metadata.pdf"
    _blank_pdf(path, 2)

    plan = align_journal_article_page_labels(
        path,
        crossref_item={"page": "e12345", "type": "journal-article"},
    )

    reader = PdfReader(str(path))
    assert plan is None
    assert reader.page_labels == ["1", "2"]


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


def test_update_page_labels_accepts_proceedings_article(tmp_path):
    path = tmp_path / "conference-paper.pdf"
    _blank_pdf(path, 4)

    plan = update_pdf_page_labels_from_crossref(
        path,
        crossref_item={"page": "20-22", "type": "proceedings-article"},
        extra_placement="front",
    )

    reader = PdfReader(str(path))
    assert plan is not None
    assert reader.page_labels == ["cover page", "20", "21", "22"]


def test_update_page_labels_accepts_book_chapter(tmp_path):
    path = tmp_path / "book-chapter.pdf"
    _blank_pdf(path, 3)

    plan = update_pdf_page_labels_from_crossref(
        path,
        crossref_item={"page": "101-103", "type": "book-chapter"},
    )

    reader = PdfReader(str(path))
    assert plan is not None
    assert reader.page_labels == ["101", "102", "103"]


def test_update_page_labels_rejects_whole_proceedings(tmp_path):
    path = tmp_path / "proceedings.pdf"
    _blank_pdf(path, 3)

    plan = update_pdf_page_labels_from_crossref(
        path,
        crossref_item={"page": "1-3", "type": "proceedings"},
    )

    reader = PdfReader(str(path))
    assert plan is None
    assert reader.page_labels == ["1", "2", "3"]
