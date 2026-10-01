from pypdf import PdfReader, PdfWriter

from pydfdoi.pdf import capture_and_write_doi_metadata


def test_capture_and_write_doi_metadata_sets_doi_url_title_and_open_page(tmp_path):
    path = tmp_path / "Readable File Name.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    writer.add_metadata({"/doi": "10.1000/example"})
    with path.open("wb") as output:
        writer.write(output)

    doi = capture_and_write_doi_metadata(path)

    reader = PdfReader(str(path))
    assert doi == "10.1000/example"
    assert reader.metadata["/doi"] == "10.1000/example"
    assert reader.metadata["/doiURL"] == "https://doi.org/10.1000/example"
    assert reader.metadata["/Title"] == "Readable File Name"
