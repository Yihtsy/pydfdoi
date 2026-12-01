from pydfdoi import normalize_doi
from pydfdoi.doi import find_doi


def test_normalize_doi_strips_common_prefixes_and_punctuation():
    assert normalize_doi("doi: 10.1000/ABC.123.") == "10.1000/ABC.123"
    assert normalize_doi("https://doi.org/10.1000/foo)") == "10.1000/foo"


def test_normalize_doi_preserves_balanced_parentheses_in_doi():
    value = "10.1044/1092-4388(2010/09-0240)"

    assert normalize_doi(value) == value


def test_normalize_doi_handles_empty_values():
    assert normalize_doi(None) is None
    assert normalize_doi("  ") is None


def test_find_doi_accepts_doi_label_and_later_pages_text():
    assert find_doi("DOI 10.1075/slcs.230") == "10.1075/slcs.230"


def test_find_doi_tolerates_pdf_spacing_around_punctuation():
    assert find_doi("DOI 10 . 1075 / slcs . 230") == "10.1075/slcs.230"


def test_find_doi_does_not_stop_before_a_spaced_suffix():
    assert find_doi("DOI 10.1515/LITY .2011.009") == "10.1515/LITY.2011.009"


def test_find_doi_stops_before_an_adjacent_url():
    text = "https://doi.org/10.5281/zenodo.3268721.https://example.org/record"
    assert find_doi(text) == "10.5281/zenodo.3268721"
