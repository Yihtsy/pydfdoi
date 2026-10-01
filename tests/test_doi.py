from pydfdoi import normalize_doi
from pydfdoi.doi import find_doi


def test_normalize_doi_strips_common_prefixes_and_punctuation():
    assert normalize_doi("doi: 10.1000/ABC.123.") == "10.1000/ABC.123"
    assert normalize_doi("https://doi.org/10.1000/foo)") == "10.1000/foo"


def test_normalize_doi_handles_empty_values():
    assert normalize_doi(None) is None
    assert normalize_doi("  ") is None


def test_find_doi_accepts_doi_label_and_later_pages_text():
    assert find_doi("DOI 10.1075/slcs.230") == "10.1075/slcs.230"


def test_find_doi_tolerates_pdf_spacing_around_punctuation():
    assert find_doi("DOI 10 . 1075 / slcs . 230") == "10.1075/slcs.230"
