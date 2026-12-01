from pydfdoi.citation import build_citation_filename, clean_filename_piece
from pathlib import Path


def test_clean_filename_piece_removes_windows_invalid_characters():
    assert clean_filename_piece(' A <bad> title: with / spaces? ') == "A bad title with spaces"


def test_build_citation_filename_uses_first_author_year_and_title():
    item = {
        "author": [{"family": "Smith"}, {"family": "Chen"}],
        "issued": {"date-parts": [[2024, 5, 1]]},
        "title": ["A Useful Paper"],
    }

    assert build_citation_filename(item) == "Smith & Chen 2024 A Useful Paper.pdf"


def test_build_citation_filename_uses_john_benjamins_book_series_editor_and_subtitle():
    item = {
        "type": "book",
        "publisher": "John Benjamins Publishing Company",
        "editor": [{"family": "Han"}, {"family": "Tarone"}],
        "published-print": {"date-parts": [[2014]]},
        "created": {"date-parts": [[2015]]},
        "title": ["Interlanguage"],
        "subtitle": ["Forty years later"],
    }

    assert (
        build_citation_filename(item, doi="10.1075/lllt.39")
        == "39. Han & Tarone (eds.) 2014 Interlanguage  Forty years later.pdf"
    )


def test_build_citation_filename_preserves_crossref_title_when_not_too_long():
    item = {
        "author": [{"family": "Smith"}],
        "issued": {"date-parts": [[2024]]},
        "title": ["Main title: Inline subtitle"],
        "subtitle": ["Crossref subtitle"],
    }

    assert build_citation_filename(item) == "Smith 2024 Main title  Inline subtitle  Crossref subtitle.pdf"


def test_build_citation_filename_splits_inline_title_only_when_too_long(tmp_path):
    item = {
        "author": [{"family": "Smith"}],
        "issued": {"date-parts": [[2024]]},
        "title": ["Main title: A very long inline subtitle"],
    }
    parent = tmp_path / ("x" * 60)
    parent.mkdir()

    assert (
        build_citation_filename(item, parent=parent, max_path_chars=len(str(parent)) + 30)
        == "Smith 2024 Main title.pdf"
    )

def test_build_citation_filename_uses_document_type_and_publisher_year_rules():
    item = {
        "type": "book",
        "publisher": "Example Publisher",
        "author": [{"family": "Smith"}],
        "published-print": {"date-parts": [[2020]]},
        "created": {"date-parts": [[2021]]},
        "title": ["The Book"],
    }

    assert build_citation_filename(item, publisher="CUP", document_type="book") == "Smith 2021 The Book.pdf"
    assert build_citation_filename(item, publisher="Routledge", document_type="book") == "Smith 2020 The Book.pdf"


def test_build_citation_filename_accepts_copyright_year_override():
    item = {
        "type": "book",
        "author": [{"family": "Smith"}],
        "created": {"date-parts": [[2021]]},
        "title": ["The Book"],
    }

    assert (
        build_citation_filename(item, document_type="book", year_override=2019)
        == "Smith 2019 The Book.pdf"
    )

def test_build_citation_filename_uses_journal_year_priority():
    item = {
        "type": "journal-article",
        "author": [{"family": "Smith"}, {"family": "Chen"}, {"family": "Jones"}],
        "published-print": {"date-parts": [[2020]]},
        "published-online": {"date-parts": [[2019]]},
        "created": {"date-parts": [[2021]]},
        "title": ["A Useful Paper"],
    }

    assert build_citation_filename(item, document_type="journal_article") == "Smith et al. 2020 A Useful Paper.pdf"


def test_build_citation_filename_formats_single_editor_and_colon_subtitle():
    item = {
        "type": "book",
        "editor": [{"family": "Miller"}],
        "created": {"date-parts": [[2022]]},
        "title": ["Main Title: Subtitle?"],
        "edition-number": "2",
    }

    assert build_citation_filename(item, document_type="book") == "Miller (ed.) 2022 Main Title  Subtitle (2nd ed.).pdf"


def test_build_citation_filename_ignores_nonnumeric_john_benjamins_suffix():
    item = {
        "type": "book",
        "publisher": "John Benjamins Publishing Company",
        "author": [{"family": "Smith"}],
        "published-print": {"date-parts": [[2023]]},
        "title": ["The Book"],
    }

    assert build_citation_filename(item, doi="10.1075/lllt.intro", document_type="book") == "Smith 2023 The Book.pdf"


def test_build_citation_filename_falls_back_to_main_title_when_full_path_is_too_long(tmp_path):
    item = {
        "type": "book",
        "author": [{"family": "Smith"}],
        "created": {"date-parts": [[2024]]},
        "title": ["Short Title"],
        "subtitle": ["A Very Long Subtitle"],
    }
    parent = tmp_path / ("x" * 60)
    parent.mkdir()

    assert (
        build_citation_filename(item, document_type="book", parent=parent, max_path_chars=len(str(parent)) + 35)
        == "Smith 2024 Short Title.pdf"
    )


def test_build_citation_filename_shortens_main_title_when_filename_is_still_too_long():
    item = {
        "author": [{"family": "Smith"}],
        "created": {"date-parts": [[2024]]},
        "title": ["A" * 400],
    }

    filename = build_citation_filename(item, parent=Path("C:/library"))

    assert filename.startswith("Smith 2024 ")
    assert filename.endswith(".pdf")
    assert len(filename) <= 255

def test_build_citation_filename_uses_correction_filename():
    item = {
        "type": "journal-article",
        "update-to": [{"type": "correction"}],
        "author": [{"family": "Smith"}],
        "created": {"date-parts": [[2024]]},
        "title": ["Correction title"],
    }

    assert build_citation_filename(item) == "Correction.pdf"
