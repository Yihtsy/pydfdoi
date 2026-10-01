"""Citation metadata formatting for filenames."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
WHITESPACE_RE = re.compile(r"\s+")


def clean_filename_piece(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = INVALID_FILENAME_CHARS.sub(" ", text)
    text = WHITESPACE_RE.sub(" ", text)
    return text.strip(" .")


def first_author_label(item: dict) -> str:
    authors = item.get("author") or []
    if not authors:
        return "Unknown"
    first = authors[0]
    family = clean_filename_piece(first.get("family") or first.get("name") or "Unknown")
    return family if len(authors) == 1 else f"{family} et al."


def item_year(item: dict) -> str:
    for key in ("published-print", "published-online", "published", "issued", "created"):
        parts = ((item.get(key) or {}).get("date-parts") or [])
        if parts and parts[0]:
            return str(parts[0][0])
    return "n.d."


def item_title(item: dict) -> str:
    titles = item.get("title") or []
    return clean_filename_piece(titles[0] if titles else "Untitled")


def build_citation_filename(item: dict, *, extension: str = ".pdf", max_name_chars: int = 180) -> str:
    filename = clean_filename_piece(f"{first_author_label(item)} {item_year(item)} {item_title(item)}")
    if len(filename) > max_name_chars:
        filename = filename[:max_name_chars].rstrip(" .")
    return f"{filename}{extension}"


def unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    for number in range(2, 1000):
        candidate = path.with_name(f"{path.stem} ({number}){path.suffix}")
        if not candidate.exists():
            return candidate
    raise FileExistsError(f"Could not find an unused filename for {path}")
