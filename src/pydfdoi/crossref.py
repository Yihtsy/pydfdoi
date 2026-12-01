"""Crossref client helpers."""

from __future__ import annotations

from functools import lru_cache
from urllib.parse import quote

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

USER_AGENT = "pydfdoi/0.1.2"
WHOLE_BOOK_TYPES = frozenset({"book", "edited-book", "monograph", "reference-book"})
_SESSION = requests.Session()
_SESSION.mount(
    "https://",
    HTTPAdapter(
        max_retries=Retry(
            total=2,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods={"GET"},
        )
    ),
)


@lru_cache(maxsize=4096)
def fetch_crossref_item(doi: str, timeout: float = 20.0) -> dict | None:
    url = f"https://api.crossref.org/works/{quote(doi, safe='')}"
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    response = _SESSION.get(url, headers=headers, timeout=timeout)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json().get("message")


def is_whole_book_type(work_type: object) -> bool:
    """Return whether Crossref identifies a work as a complete book."""
    return isinstance(work_type, str) and work_type in WHOLE_BOOK_TYPES
