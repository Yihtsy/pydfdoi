from pydfdoi.citation import build_citation_filename, clean_filename_piece


def test_clean_filename_piece_removes_windows_invalid_characters():
    assert clean_filename_piece(' A <bad> title: with / spaces? ') == "A bad title with spaces"


def test_build_citation_filename_uses_first_author_year_and_title():
    item = {
        "author": [{"family": "Smith"}, {"family": "Chen"}],
        "issued": {"date-parts": [[2024, 5, 1]]},
        "title": ["A Useful Paper"],
    }

    assert build_citation_filename(item) == "Smith et al. 2024 A Useful Paper.pdf"
