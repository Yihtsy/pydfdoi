from pydfdoi.book import extract_book_metadata_from_text, hyphenate_isbn13, is_valid_isbn13


def test_extracts_taylor_and_francis_line_based_isbns_and_copyright_year():
    text = """
    First edition published by Routledge 2021
    © 2025 Tatyana Karpenko-Seccombe
    ISBN: 978‑1‑032‑73189‑6 (hbk)
    ISBN: 978‑1‑032‑73186‑5 (pbk)
    ISBN: 978‑1‑003‑42712‑4 (ebk)
    """

    metadata = extract_book_metadata_from_text(text, page_number=4)

    assert metadata.isbn_hardcover == "978-1-032-73189-6"
    assert metadata.isbn_paperback == "978-1-032-73186-5"
    assert metadata.isbn_ebook == "978-1-003-42712-4"
    assert metadata.copyright_year == 2025
    assert {record.page_number for record in metadata.isbn_records} == {4}


def test_extracts_compact_pipe_separated_isbns():
    text = (
        "ISBN 9781032731896 (hardback) | ISBN 9781032731865 (paperback) | "
        "ISBN 9781003427124 (ebook)"
    )

    metadata = extract_book_metadata_from_text(text)

    assert [record.format for record in metadata.isbn_records] == ["hardcover", "paperback", "ebook"]
    assert [record.isbn for record in metadata.isbn_records] == [
        "978-1-032-73189-6",
        "978-1-032-73186-5",
        "978-1-003-42712-4",
    ]


def test_records_pdf_and_epub_separately_from_generic_ebook():
    text = """
    ISBN 9781032731896 (PDF)
    ISBN 9781032731865 (ePub)
    ISBN 9781003427124 (electronic)
    """

    metadata = extract_book_metadata_from_text(text)

    assert metadata.isbn_pdf == "978-1-032-73189-6"
    assert metadata.isbn_epub == "978-1-032-73186-5"
    assert metadata.isbn_ebook == "978-1-003-42712-4"


def test_accepts_format_before_number_and_common_extended_labels():
    text = """
    ISBN (PDF): 9781032731896
    EPUB ISBN 9781032731865
    ISBN 9781003427124 (hbk : alk. paper)
    """

    metadata = extract_book_metadata_from_text(text)

    assert metadata.isbn_pdf == "978-1-032-73189-6"
    assert metadata.isbn_epub == "978-1-032-73186-5"
    assert metadata.isbn_hardcover == "978-1-003-42712-4"


def test_copyright_year_requires_copyright_symbol():
    metadata = extract_book_metadata_from_text("First edition published by Routledge 2021")

    assert metadata.copyright_year is None


def test_invalid_isbn_is_ignored():
    assert not is_valid_isbn13("9781032731897")
    assert hyphenate_isbn13("9781032731897") is None
    assert not extract_book_metadata_from_text("ISBN 9781032731897 (hardback)").isbn_records
