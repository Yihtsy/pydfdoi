from pathlib import Path

import pydfdoi.page_prefixes as page_prefixes


def test_extract_page_range_from_jql_pp_header(monkeypatch):
    monkeypatch.setattr(
        page_prefixes,
        "_extract_text_page",
        lambda path, page_number: "Journal of Quantitative Linguistics\n1994, Vol. 1, No. 2, pp. 144-147",
    )

    info = page_prefixes.extract_page_range_from_pdf(Path("article.pdf"))

    assert info is not None
    assert info["year"] == "1994"
    assert info["pages"] == "144–147"
    assert info["first_page"] == "144"


def test_extract_page_range_from_named_journal_header(monkeypatch):
    monkeypatch.setattr(
        page_prefixes,
        "_extract_text_page",
        lambda path, page_number: "Cognitive Linguistics 1-1 (1990), 151 -174 0936-5907",
    )

    info = page_prefixes.extract_page_range_from_pdf(Path("article.pdf"))

    assert info is not None
    assert info["year"] == "1990"
    assert info["pages"] == "151–174"


def test_extract_page_range_accepts_windows_control_dash(monkeypatch):
    monkeypatch.setattr(
        page_prefixes,
        "_extract_text_page",
        lambda path, page_number: "Linguistic Typology 6 (2002), 95\x96133 1430-0532",
    )

    info = page_prefixes.extract_page_range_from_pdf(Path("article.pdf"))

    assert info is not None
    assert info["pages"] == "95–133"


def test_extract_page_range_accepts_space_inside_year_parentheses(monkeypatch):
    monkeypatch.setattr(
        page_prefixes,
        "_extract_text_page",
        lambda path, page_number: "Linguistic Typology 6( 2002), 289–316 1430-0532",
    )

    info = page_prefixes.extract_page_range_from_pdf(Path("article.pdf"))

    assert info is not None
    assert info["pages"] == "289–316"


def test_extract_page_range_from_modern_de_gruyter_header(monkeypatch):
    monkeypatch.setattr(
        page_prefixes,
        "_extract_text_page",
        lambda path, page_number: "Linguistic Typology 2021; 25(2): 389 – 400",
    )

    info = page_prefixes.extract_page_range_from_pdf(Path("review.pdf"))

    assert info is not None
    assert info["year"] == "2021"
    assert info["pages"] == "389–400"


def test_extract_page_range_from_modern_jql_header(monkeypatch):
    monkeypatch.setattr(
        page_prefixes,
        "_extract_text_page",
        lambda path, page_number: "Journal of Quantitative Linguistics, 2017\nvol. 24, no. 4, 289–318",
    )

    info = page_prefixes.extract_page_range_from_pdf(Path("article.pdf"))

    assert info is not None
    assert info["year"] == "2017"
    assert info["pages"] == "289–318"


def test_extract_single_start_page_from_named_journal_header(monkeypatch):
    monkeypatch.setattr(
        page_prefixes,
        "_extract_text_page",
        lambda path, page_number: "Book Reviews Linguistic Typology 6\x961 107",
    )

    info = page_prefixes.extract_page_range_from_pdf(Path("review.pdf"))

    assert info is not None
    assert info["first_page"] == "107"
    assert info["last_page"] == "107"


def test_named_single_page_precedes_reference_pp_range(monkeypatch):
    monkeypatch.setattr(
        page_prefixes,
        "_extract_text_page",
        lambda path, page_number: "Book Reviews Linguistic Typology 6\x961 107\nsee pp. 14\x9616",
    )

    info = page_prefixes.extract_page_range_from_pdf(Path("review.pdf"))

    assert info is not None
    assert info["first_page"] == "107"


def test_page_range_ignores_reference_patterns_below_header(monkeypatch):
    monkeypatch.setattr(
        page_prefixes,
        "_extract_text_page",
        lambda path, page_number: "Article header without pages\n" + ("body " * 500) + "(2011), 15, 35-40",
    )

    assert page_prefixes.extract_page_range_from_pdf(Path("article.pdf")) is None


def test_page_prefix_info_does_not_scan_last_page_by_default(monkeypatch):
    requested_pages = []

    def fake_extract(path, page_number=0):
        requested_pages.append(page_number)
        return None

    monkeypatch.setattr(page_prefixes, "extract_page_range_from_pdf", fake_extract)
    monkeypatch.setattr(page_prefixes, "extract_doi", lambda *args, **kwargs: None)

    assert page_prefixes.extract_page_prefix_info(Path("article.pdf")) is None
    assert requested_pages == [None]


def test_page_prefix_info_prefers_printed_pdf_pages_over_doi(monkeypatch):
    monkeypatch.setattr(
        page_prefixes,
        "extract_page_range_from_pdf",
        lambda path, page_number=0: {
            "year": "1994",
            "volume": "1",
            "issue": "2",
            "pages": "144–147",
            "first_page": "144",
            "last_page": "147",
        },
    )
    monkeypatch.setattr(page_prefixes, "extract_doi", lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError()))

    info = page_prefixes.extract_page_prefix_info(Path("Best 1994 Article.pdf"))

    assert info is not None
    assert info.doi is None
    assert info.article_num == 144
    assert info.year == "1994"
