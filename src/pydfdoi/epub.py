"""Local metadata extraction and citation renaming for journal EPUB files."""

from __future__ import annotations

from dataclasses import dataclass
from html import unescape
from pathlib import Path, PurePosixPath
from posixpath import normpath
import re
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from .citation import build_citation_filename, unique_path
from .doi import normalize_doi


CONTAINER_NS = "urn:oasis:names:tc:opendocument:xmlns:container"
DC_NS = "http://purl.org/dc/elements/1.1/"
OPF_NS = "http://www.idpf.org/2007/opf"
XHTML_NS = "http://www.w3.org/1999/xhtml"
DEFAULT_ARTICLE_PATH = "EPUB/xhtml/index.xhtml"
YEAR_RE = re.compile(r"^(?P<year>(?:18|19|20|21)\d{2})(?:$|[-/])")
WHITESPACE_RE = re.compile(r"\s+")
HTML_TAG_RE = re.compile(r"<[^>]+>")
FAST_TITLE_RE = re.compile(
    r"<h1\b(?=[^>]*\bproperty=['\"]name['\"])[^>]*>(?P<value>.*?)</h1>",
    re.IGNORECASE | re.DOTALL,
)
FAST_YEAR_RE = re.compile(
    r"\bproperty=['\"]datePublished['\"][^>]*>\s*(?P<year>(?:18|19|20|21)\d{2})",
    re.IGNORECASE,
)
FAST_AUTHOR_RE = re.compile(
    r"<span\b(?=[^>]*\bproperty=['\"]givenName['\"])[^>]*>(?P<given>.*?)</span>\s*"
    r"<span\b(?=[^>]*\bproperty=['\"]familyName['\"])[^>]*>(?P<family>.*?)</span>",
    re.IGNORECASE | re.DOTALL,
)
FAST_DOI_RE = re.compile(
    r"<a\b(?=[^>]*\bproperty=['\"]sameAs['\"])(?=[^>]*\bhref=['\"](?P<href>[^'\"]+)['\"])[^>]*>",
    re.IGNORECASE,
)
FAST_JOURNAL_RE = re.compile(
    r"<span\b(?=[^>]*\bproperty=['\"]isPartOf['\"])(?=[^>]*\btypeof=['\"]Periodical['\"])[^>]*>\s*"
    r"<span\b(?=[^>]*\bproperty=['\"]name['\"])[^>]*>(?P<value>.*?)</span>",
    re.IGNORECASE | re.DOTALL,
)


@dataclass(frozen=True)
class EpubAuthor:
    """One author as represented by structured EPUB metadata."""

    given_name: str | None
    family_name: str
    full_name: str


@dataclass(frozen=True)
class EpubArticleMetadata:
    """Citation fields read locally from a journal EPUB."""

    path: Path
    doi: str | None
    title: str
    main_title: str
    subtitle: str | None
    authors: tuple[EpubAuthor, ...]
    published_year: int
    journal: str | None = None

    @property
    def citation_author(self) -> str:
        """Return the same author label used by PDF citation filenames."""
        families = [author.family_name for author in self.authors]
        if len(families) == 1:
            return families[0]
        if len(families) == 2:
            return f"{families[0]} & {families[1]}"
        return f"{families[0]} et al."

    def as_citation_item(self) -> dict:
        """Return a Crossref-shaped item for the shared filename formatter."""
        return {
            "type": "journal-article",
            "author": [
                {
                    "given": author.given_name,
                    "family": author.family_name,
                }
                for author in self.authors
            ],
            "published-print": {"date-parts": [[self.published_year]]},
            # Keep the complete title in one field. This matches the existing
            # PDF/Crossref rename behavior for an inline colon subtitle.
            "title": [self.title],
        }


@dataclass
class EpubResult:
    """Result of one EPUB workflow."""

    path: Path
    ok: bool
    doi: str | None = None
    renamed_to: Path | None = None
    error: str | None = None


def _clean_text(element: ElementTree.Element | None) -> str | None:
    if element is None:
        return None
    text = WHITESPACE_RE.sub(" ", "".join(element.itertext())).strip()
    return text or None


def _clean_markup_text(value: str) -> str:
    return WHITESPACE_RE.sub(" ", unescape(HTML_TAG_RE.sub("", value))).strip()


def _extract_taylor_francis_fast(
    archive: ZipFile,
    epub_path: Path,
) -> EpubArticleMetadata | None:
    """Extract the observed T&F fields with one member read and no DOM build."""
    try:
        source = archive.read(DEFAULT_ARTICLE_PATH).decode("utf-8-sig")
    except (KeyError, UnicodeDecodeError):
        return None

    title_match = FAST_TITLE_RE.search(source)
    year_match = FAST_YEAR_RE.search(source)
    author_matches = tuple(FAST_AUTHOR_RE.finditer(source))
    doi_match = FAST_DOI_RE.search(source)
    if not title_match or not year_match or not author_matches or not doi_match:
        return None

    title = _clean_markup_text(title_match.group("value"))
    authors = tuple(
        EpubAuthor(
            given_name=_clean_markup_text(match.group("given")) or None,
            family_name=_clean_markup_text(match.group("family")),
            full_name=" ".join(
                part
                for part in (
                    _clean_markup_text(match.group("given")),
                    _clean_markup_text(match.group("family")),
                )
                if part
            ),
        )
        for match in author_matches
    )
    if not title or any(not author.family_name for author in authors):
        return None
    doi = normalize_doi(unescape(doi_match.group("href")))
    if not doi:
        return None
    journal_match = FAST_JOURNAL_RE.search(source)
    main_title, subtitle = _split_title(title)
    return EpubArticleMetadata(
        path=epub_path,
        doi=doi,
        title=title,
        main_title=main_title,
        subtitle=subtitle,
        authors=authors,
        published_year=int(year_match.group("year")),
        journal=_clean_markup_text(journal_match.group("value")) if journal_match else None,
    )


def _split_title(title: str) -> tuple[str, str | None]:
    if ":" not in title:
        return title, None
    main_title, subtitle = title.split(":", 1)
    main_title = main_title.strip()
    subtitle = subtitle.strip()
    return main_title or title, subtitle or None


def _family_from_full_name(full_name: str) -> str:
    """Conservatively derive a family name when only dc:creator is present."""
    if "," in full_name:
        family = full_name.split(",", 1)[0].strip()
        if family:
            return family
    pieces = full_name.split()
    if not pieces:
        raise RuntimeError("EPUB contains an empty author name")
    return pieces[-1]


def _read_xml(archive: ZipFile, member: str) -> ElementTree.Element:
    try:
        with archive.open(member) as stream:
            return ElementTree.parse(stream).getroot()
    except KeyError as exc:
        raise RuntimeError(f"EPUB member is missing: {member}") from exc
    except ElementTree.ParseError as exc:
        raise RuntimeError(f"EPUB XML is invalid: {member}") from exc


def _package_path(archive: ZipFile) -> str:
    container = _read_xml(archive, "META-INF/container.xml")
    rootfile = container.find(f".//{{{CONTAINER_NS}}}rootfile")
    package_path = rootfile.get("full-path") if rootfile is not None else None
    if not package_path:
        raise RuntimeError("EPUB container does not identify a package document")
    return package_path


def _content_path(package: ElementTree.Element, package_path: str) -> str:
    manifest = {
        item.get("id"): item
        for item in package.findall(f".//{{{OPF_NS}}}manifest/{{{OPF_NS}}}item")
        if item.get("id")
    }
    candidates = [
        item
        for item in manifest.values()
        if item.get("media-type") == "application/xhtml+xml" and item.get("href")
    ]
    content = next(
        (item for item in candidates if PurePosixPath(item.get("href", "")).name.casefold() == "index.xhtml"),
        None,
    )
    if content is None:
        first_ref = package.find(f".//{{{OPF_NS}}}spine/{{{OPF_NS}}}itemref")
        content = manifest.get(first_ref.get("idref")) if first_ref is not None else None
    if content is None or not content.get("href"):
        raise RuntimeError("EPUB package has no readable XHTML article document")
    return normpath(str(PurePosixPath(package_path).parent / content.get("href")))


def _opf_creators(package: ElementTree.Element) -> tuple[EpubAuthor, ...]:
    authors: list[EpubAuthor] = []
    for element in package.findall(f".//{{{DC_NS}}}creator"):
        full_name = _clean_text(element)
        if not full_name:
            continue
        authors.append(EpubAuthor(None, _family_from_full_name(full_name), full_name))
    return tuple(authors)


def _xhtml_authors(article: ElementTree.Element) -> tuple[EpubAuthor, ...]:
    authors: list[EpubAuthor] = []
    for element in article.findall(".//*[@property='author']"):
        if element.get("typeof") != "Person":
            continue
        given = _clean_text(element.find(".//*[@property='givenName']"))
        family = _clean_text(element.find(".//*[@property='familyName']"))
        if not family:
            continue
        full_name = " ".join(piece for piece in (given, family) if piece)
        authors.append(EpubAuthor(given, family, full_name))
    return tuple(authors)


def _first_property_text(article: ElementTree.Element, property_name: str) -> str | None:
    return _clean_text(article.find(f".//*[@property='{property_name}']"))


def extract_epub_metadata(path: Path | str) -> EpubArticleMetadata:
    """Extract citation metadata from an EPUB without a network request."""
    epub_path = Path(path).resolve()
    if epub_path.suffix.casefold() != ".epub":
        raise RuntimeError("Not an EPUB file")
    if not epub_path.exists():
        raise RuntimeError("File does not exist")

    try:
        with ZipFile(epub_path) as archive:
            fast_metadata = _extract_taylor_francis_fast(archive, epub_path)
            if fast_metadata is not None:
                return fast_metadata

            package: ElementTree.Element | None = None
            package_path: str | None = None

            def load_package() -> ElementTree.Element:
                nonlocal package, package_path
                if package is None:
                    package_path = _package_path(archive)
                    package = _read_xml(archive, package_path)
                return package

            # Taylor & Francis journal EPUBs consistently put the complete
            # structured article in this member. Reading it directly avoids
            # parsing container.xml and package.opf in the normal fast path.
            try:
                archive.getinfo(DEFAULT_ARTICLE_PATH)
                has_default_article = True
            except KeyError:
                has_default_article = False
            if has_default_article:
                article = _read_xml(archive, DEFAULT_ARTICLE_PATH)
            else:
                package_document = load_package()
                article = _read_xml(
                    archive,
                    _content_path(package_document, package_path or ""),
                )

            title = _clean_text(article.find(f".//{{{XHTML_NS}}}h1[@property='name']"))
            if not title:
                title = _clean_text(load_package().find(f".//{{{DC_NS}}}title"))
            if not title:
                raise RuntimeError("EPUB title was not found")

            authors = _xhtml_authors(article)
            if not authors:
                authors = _opf_creators(load_package())
            if not authors:
                raise RuntimeError("EPUB authors were not found")

            year_text = _first_property_text(article, "datePublished")
            if not year_text:
                year_text = _clean_text(load_package().find(f".//{{{DC_NS}}}date"))
            year_match = YEAR_RE.match(year_text or "")
            if not year_match:
                raise RuntimeError("EPUB publication year was not found")

            doi_link = article.find(".//*[@property='sameAs']")
            doi_value = doi_link.get("href") if doi_link is not None else None
            doi = normalize_doi(doi_value) if doi_value else None
            if not doi:
                identifiers = [
                    _clean_text(element)
                    for element in load_package().findall(f".//{{{DC_NS}}}identifier")
                ]
                doi = next(
                    (normalized for value in identifiers if value and (normalized := normalize_doi(value))),
                    None,
                )
    except BadZipFile as exc:
        raise RuntimeError("Invalid EPUB ZIP container") from exc

    main_title, subtitle = _split_title(title)
    return EpubArticleMetadata(
        path=epub_path,
        doi=doi,
        title=title,
        main_title=main_title,
        subtitle=subtitle,
        authors=authors,
        published_year=int(year_match.group("year")),
        journal=_journal_name(article),
    )


def _journal_name(article: ElementTree.Element) -> str | None:
    for element in article.findall(".//*[@property='isPartOf']"):
        if element.get("typeof") == "Periodical":
            return _clean_text(element.find(".//*[@property='name']"))
    return None


def process_epub_rename(path: Path | str, *, dry_run: bool = False) -> EpubResult:
    """Rename a journal EPUB from its embedded citation metadata."""
    epub_path = Path(path)
    try:
        metadata = extract_epub_metadata(epub_path)
        filename = build_citation_filename(
            metadata.as_citation_item(),
            doi=metadata.doi,
            document_type="journal_article",
            extension=metadata.path.suffix,
            parent=metadata.path.parent,
        )
        target = metadata.path.with_name(filename)
        if target.exists() and target != metadata.path:
            target = unique_path(target)
        if target != metadata.path and not dry_run:
            metadata.path.rename(target)
        return EpubResult(
            path=metadata.path,
            ok=True,
            doi=metadata.doi,
            renamed_to=target,
        )
    except Exception as exc:
        return EpubResult(path=epub_path.resolve(), ok=False, error=str(exc))
