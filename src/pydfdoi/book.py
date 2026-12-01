"""Book copyright-page metadata extraction."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from pathlib import Path

from pypdf import PdfReader


ISBN_SEPARATOR = r"[\s\-\u00ad\u058a\u1806\u2010-\u2015\u2212\ufe58\ufe63\uff0d]*"
ISBN_RE = re.compile(
    rf"\b(?:(?P<leading>e-?pdf|e-?pub)[ \t]+)?(?P<electronic>e-?[ \t]*)?ISBN(?:-?13)?[ \t]*"
    rf"(?:\((?P<prefix_parenthetical>[^)\r\n]{{1,40}})\)[ \t]*)?:?[ \t]*"
    rf"(?P<isbn>97[89](?:{ISBN_SEPARATOR}\d){{10}})"
    rf"[ \t]*(?:\((?P<parenthetical>[^)\r\n]{{1,40}})\)|"
    rf"(?P<plain>hardback|hardcover|hbk|cloth|paperback|softback|pbk|"
    rf"e-?book|ebk|electronic|e-?pdf|pdf|e-?pub|epub))?",
    re.IGNORECASE,
)
COPYRIGHT_YEAR_RE = re.compile(
    r"©\s*(?:copyright(?:ed)?(?:\s+in)?\s*)?(?P<year>(?:18|19|20|21)\d{2})",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class IsbnRecord:
    """One format-specific ISBN found in copyright-page text."""

    isbn: str
    format: str
    label: str | None = None
    page_number: int | None = None


@dataclass(frozen=True)
class BookPageMetadata:
    """Metadata read directly from a book's front matter."""

    isbn_records: tuple[IsbnRecord, ...] = ()
    copyright_year: int | None = None

    def isbn_for(self, format_name: str) -> str | None:
        """Return the first ISBN recorded for a canonical format name."""
        return next((record.isbn for record in self.isbn_records if record.format == format_name), None)

    @property
    def isbn_hardcover(self) -> str | None:
        return self.isbn_for("hardcover")

    @property
    def isbn_paperback(self) -> str | None:
        return self.isbn_for("paperback")

    @property
    def isbn_ebook(self) -> str | None:
        return self.isbn_for("ebook")

    @property
    def isbn_pdf(self) -> str | None:
        return self.isbn_for("pdf")

    @property
    def isbn_epub(self) -> str | None:
        return self.isbn_for("epub")


def _isbn13_check_digit(digits: str) -> str:
    total = sum(int(value) * (1 if index % 2 == 0 else 3) for index, value in enumerate(digits[:12]))
    return str((10 - total % 10) % 10)


def is_valid_isbn13(value: str | None) -> bool:
    """Return whether *value* contains a valid ISBN-13."""
    digits = re.sub(r"\D", "", value or "")
    return len(digits) == 13 and digits[:3] in {"978", "979"} and digits[-1] == _isbn13_check_digit(digits)


@lru_cache(maxsize=1)
def _isbn_range_rules() -> tuple[dict[str, tuple[tuple[int, int, int], ...]], tuple[tuple[int, int, int], ...]]:
    """Load the International ISBN Agency range rules bundled with the package."""
    root = ET.parse(files("pydfdoi").joinpath("data/isbn-ranges.xml")).getroot()
    groups: dict[str, tuple[tuple[int, int, int], ...]] = {}
    for group in root.findall("./RegistrationGroups/Group"):
        prefix = group.findtext("Prefix")
        if not prefix:
            continue
        rules = []
        for rule in group.findall("./Rules/Rule"):
            bounds = (rule.findtext("Range") or "").split("-", 1)
            length = int(rule.findtext("Length") or 0)
            if len(bounds) == 2 and length:
                rules.append((int(bounds[0]), int(bounds[1]), length))
        groups[prefix] = tuple(rules)

    ean_rules = []
    for ean in root.findall("./EAN.UCCPrefixes/EAN.UCC"):
        prefix = ean.findtext("Prefix")
        if prefix not in {"978", "979"}:
            continue
        for rule in ean.findall("./Rules/Rule"):
            bounds = (rule.findtext("Range") or "").split("-", 1)
            length = int(rule.findtext("Length") or 0)
            if len(bounds) == 2 and length:
                # Include the EAN in the lookup key because 978 and 979 have
                # separate registration-group allocations.
                ean_rules.append((int(prefix + bounds[0]), int(prefix + bounds[1]), length))
    return groups, tuple(ean_rules)


def hyphenate_isbn13(value: str) -> str | None:
    """Validate and hyphenate an ISBN-13 using official allocation ranges."""
    digits = re.sub(r"\D", "", value)
    if not is_valid_isbn13(digits):
        return None

    try:
        groups, ean_rules = _isbn_range_rules()
        registration_probe = int(digits[:10])
        group_length = next(length for start, end, length in ean_rules if start <= registration_probe <= end)
        group = digits[3 : 3 + group_length]
        group_rules = groups[f"{digits[:3]}-{group}"]
        registrant_probe = int(digits[3 + group_length : 10 + group_length])
        registrant_length = next(
            length for start, end, length in group_rules if start <= registrant_probe <= end
        )
    except (KeyError, StopIteration, ValueError):
        # A newly allocated range may postdate the bundled range file. Return a
        # stable EAN-payload-check representation rather than inventing group
        # boundaries.
        return f"{digits[:3]}-{digits[3:-1]}-{digits[-1]}"

    registrant_start = 3 + group_length
    publication_start = registrant_start + registrant_length
    return "-".join(
        (
            digits[:3],
            group,
            digits[registrant_start:publication_start],
            digits[publication_start:-1],
            digits[-1],
        )
    )


def _canonical_format(label: str | None) -> str:
    normalized = re.sub(r"[^a-z]", "", (label or "").casefold())
    if "epub" in normalized:
        return "epub"
    if "pdf" in normalized:
        return "pdf"
    if any(name in normalized for name in ("hardback", "hardcover", "cloth")) or normalized.startswith("hbk"):
        return "hardcover"
    if any(name in normalized for name in ("paperback", "softback")) or normalized.startswith("pbk"):
        return "paperback"
    if any(name in normalized for name in ("ebook", "electronic", "digital")) or normalized.startswith("ebk"):
        return "ebook"
    return "unspecified"


def extract_book_metadata_from_text(text: str | None, *, page_number: int | None = None) -> BookPageMetadata:
    """Extract format-specific ISBNs and a ©-prefixed year from text."""
    source = text or ""
    records: list[IsbnRecord] = []
    seen: set[tuple[str, str]] = set()
    for match in ISBN_RE.finditer(source):
        isbn = hyphenate_isbn13(match.group("isbn"))
        if not isbn:
            continue
        label = (
            match.group("prefix_parenthetical")
            or match.group("parenthetical")
            or match.group("plain")
            or match.group("leading")
            or ("ebook" if match.group("electronic") else None)
        )
        format_name = _canonical_format(label)
        key = (isbn, format_name)
        if key in seen:
            continue
        seen.add(key)
        records.append(IsbnRecord(isbn=isbn, format=format_name, label=label, page_number=page_number))

    year_match = COPYRIGHT_YEAR_RE.search(source)
    copyright_year = int(year_match.group("year")) if year_match else None
    return BookPageMetadata(tuple(records), copyright_year)


def extract_book_metadata(path: Path | str, *, max_pages: int = 20) -> BookPageMetadata:
    """Scan front matter for ISBN variants and an explicit copyright year."""
    reader = PdfReader(str(path))
    records: list[IsbnRecord] = []
    seen: set[tuple[str, str]] = set()
    copyright_year: int | None = None
    for index in range(min(len(reader.pages), max_pages)):
        try:
            text = reader.pages[index].extract_text() or ""
        except Exception:
            continue
        page_metadata = extract_book_metadata_from_text(text, page_number=index + 1)
        for record in page_metadata.isbn_records:
            key = (record.isbn, record.format)
            if key not in seen:
                seen.add(key)
                records.append(record)
        if copyright_year is None and page_metadata.copyright_year is not None:
            copyright_year = page_metadata.copyright_year
    return BookPageMetadata(tuple(records), copyright_year)
