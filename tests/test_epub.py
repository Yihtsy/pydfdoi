from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from pydfdoi.epub import extract_epub_metadata, process_epub_rename


def _write_epub(
    path: Path,
    *,
    title: str = "Main title: descriptive subtitle",
    year: int = 2026,
    authors: tuple[tuple[str, str], ...] = (("Xinxin", "Yang"), ("Wen", "Ma"), ("Ray", "Wilkinson")),
    doi: str = "10.1080/02687038.2025.2516047",
    include_package: bool = True,
) -> None:
    container = """<?xml version="1.0"?>
<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
  <rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""
    creators = "".join(f"<dc:creator>{given} {family}</dc:creator>" for given, family in authors)
    package = f"""<?xml version="1.0"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="uid">{doi}</dc:identifier>
    <dc:title>{title}</dc:title>{creators}
    <meta property="dcterms:modified">2030-01-01T00:00:00Z</meta>
  </metadata>
  <manifest><item id="index" href="xhtml/index.xhtml" media-type="application/xhtml+xml"/></manifest>
  <spine><itemref idref="index"/></spine>
</package>"""
    author_markup = "".join(
        f'<span property="author" typeof="Person"><span property="givenName">{given}</span> '
        f'<span property="familyName">{family}</span></span>'
        for given, family in authors
    )
    article = f"""<?xml version="1.0"?>
<html xmlns="http://www.w3.org/1999/xhtml"><body>
<article typeof="ScholarlyArticle">
  <span property="isPartOf" typeof="Periodical"><span property="name">Aphasiology</span></span>
  <span property="datePublished">{year}</span>
  <a property="sameAs" href="https://doi.org/{doi}">DOI</a>
  <h1 property="name">{title}</h1>
  <div class="authors">{author_markup}</div>
</article>
</body></html>"""
    with ZipFile(path, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip", compress_type=ZIP_STORED)
        if include_package:
            archive.writestr("META-INF/container.xml", container, compress_type=ZIP_DEFLATED)
            archive.writestr("EPUB/package.opf", package, compress_type=ZIP_DEFLATED)
        archive.writestr("EPUB/xhtml/index.xhtml", article, compress_type=ZIP_DEFLATED)


def test_extract_epub_metadata_uses_structured_publication_fields(tmp_path):
    path = tmp_path / "article.epub"
    _write_epub(path)

    metadata = extract_epub_metadata(path)

    assert metadata.doi == "10.1080/02687038.2025.2516047"
    assert metadata.title == "Main title: descriptive subtitle"
    assert metadata.main_title == "Main title"
    assert metadata.subtitle == "descriptive subtitle"
    assert metadata.published_year == 2026
    assert metadata.journal == "Aphasiology"
    assert [author.family_name for author in metadata.authors] == ["Yang", "Ma", "Wilkinson"]
    assert metadata.citation_author == "Yang et al."


def test_extract_epub_metadata_formats_two_author_citation(tmp_path):
    path = tmp_path / "article.epub"
    _write_epub(path, authors=(("Charles", "Ellis"), ("Molly", "Jacobs")))

    metadata = extract_epub_metadata(path)

    assert metadata.citation_author == "Ellis & Jacobs"


def test_extract_epub_metadata_fast_path_needs_only_article_xhtml(tmp_path):
    path = tmp_path / "article.epub"
    _write_epub(path, include_package=False)

    metadata = extract_epub_metadata(path)

    assert metadata.citation_author == "Yang et al."
    assert metadata.published_year == 2026
    assert metadata.doi == "10.1080/02687038.2025.2516047"


def test_process_epub_rename_uses_embedded_metadata_without_network(tmp_path):
    path = tmp_path / "10.1080_example.epub"
    _write_epub(path)

    result = process_epub_rename(path)

    assert result.ok is True
    assert result.renamed_to.name == "Yang et al. 2026 Main title  descriptive subtitle.epub"
    assert result.renamed_to.exists()
    assert not path.exists()


def test_process_epub_rename_preserves_existing_target(tmp_path):
    path = tmp_path / "source.epub"
    existing = tmp_path / "Yang et al. 2026 Main title  descriptive subtitle.epub"
    _write_epub(path)
    _write_epub(existing)

    result = process_epub_rename(path)

    assert result.ok is True
    assert result.renamed_to.name == "Yang et al. 2026 Main title  descriptive subtitle (2).epub"
    assert existing.exists()
    assert result.renamed_to.exists()


def test_process_epub_rename_dry_run_does_not_move_file(tmp_path):
    path = tmp_path / "source.epub"
    _write_epub(path)

    result = process_epub_rename(path, dry_run=True)

    assert result.ok is True
    assert result.renamed_to.name == "Yang et al. 2026 Main title  descriptive subtitle.epub"
    assert path.exists()
    assert not result.renamed_to.exists()
