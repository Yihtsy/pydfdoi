from pydfdoi.publishers import doi_prefix, publisher_for_doi, publisher_for_name


def test_doi_prefix_extracts_registrant_prefix():
    assert doi_prefix("https://doi.org/10.1016/j.test.2024.01.001") == "10.1016"


def test_publisher_for_doi_finds_common_prefixes():
    publisher = publisher_for_doi("10.1038/s41586-020-2649-2")

    assert publisher is not None
    assert publisher.abbreviation == "Nature"


def test_publisher_for_name_matches_aliases():
    publisher = publisher_for_name("John Wiley & Sons")

    assert publisher is not None
    assert publisher.abbreviation == "Wiley"


def test_ambiguous_elsevier_prefix_stays_general():
    publisher = publisher_for_doi("10.1016/j.cell.2024.01.001")

    assert publisher is not None
    assert publisher.abbreviation == "Elsevier"


def test_publisher_for_name_accepts_name_with_suffix():
    publisher = publisher_for_name("Springer Nature Switzerland AG")

    assert publisher is not None
    assert publisher.abbreviation == "Springer"


def test_john_benjamins_prefix_is_known():
    publisher = publisher_for_doi("10.1075/slcs.230")

    assert publisher is not None
    assert publisher.abbreviation == "John Benjamins"


def test_new_observed_book_publishers_are_separate_entries():
    lexington = publisher_for_name("Lexington Books/Fortress Academic")
    rowman = publisher_for_name("Rowman & Littlefield Publishers, Incorporated")
    csli = publisher_for_name("CSLI")
    cengage = publisher_for_name("Cengage Learning - M.U.A")
    ump = publisher_for_name("University of Michigan Press")

    assert lexington is not None
    assert lexington.abbreviation == "Lexington Books/Fortress Academic"
    assert rowman is not None
    assert rowman.abbreviation == "Rowman & Littlefield Publishers"
    assert csli is not None
    assert csli.abbreviation == "CSLI"
    assert cengage is not None
    assert cengage.abbreviation == "Cengage"
    assert ump is not None
    assert ump.abbreviation == "UMP"
