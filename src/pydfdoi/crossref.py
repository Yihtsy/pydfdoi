"""Crossref client helpers."""

from __future__ import annotations

from urllib.parse import quote

import requests

USER_AGENT = "pydfdoi/0.1.2"


def fetch_crossref_item(doi: str, timeout: float = 20.0) -> dict | None:
    url = f"https://api.crossref.org/works/{quote(doi, safe='')}"
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    response = requests.get(url, headers=headers, timeout=timeout)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json().get("message")
