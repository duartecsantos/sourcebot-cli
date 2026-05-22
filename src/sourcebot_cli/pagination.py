"""RFC 8288 ``Link`` header parser and auto-pagination helpers.

SourceBot's paginated endpoints (repos, commits, authors, audit) return
standard ``Link`` headers with ``rel="next"``, ``rel="prev"``, etc.
The ``--all`` flag on list commands triggers :func:`auto_paginate`, which
follows ``rel="next"`` until exhausted.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Callable
from typing import Any

_LINK_RE = re.compile(r'<([^>]+)>;\s*rel="([^"]+)"')


def parse_link_header(header: str | None) -> dict[str, str]:
    """Parse an RFC 8288 Link header into a ``{rel: url}`` mapping.

    >>> parse_link_header('<https://sb.io/api/repos?page=2>; rel="next"')
    {'next': 'https://sb.io/api/repos?page=2'}
    """
    if not header:
        return {}
    return {rel: url for url, rel in _LINK_RE.findall(header)}


def auto_paginate(
    fetch_page: Callable[[int], tuple[list[Any], dict[str, str]]],
    *,
    start_page: int = 1,
) -> list[Any]:
    """Fetch all pages by following ``rel="next"`` links.

    Parameters
    ----------
    fetch_page:
        Callable that takes a page number and returns
        ``(items, link_header_dict)``.
    start_page:
        First page to fetch (default 1).

    Returns
    -------
    list:
        Concatenated items from all pages.
    """
    all_items: list[Any] = []
    page = start_page

    while True:
        items, links = fetch_page(page)
        all_items.extend(items)

        # Progress on stderr so it doesn't pollute stdout.
        sys.stderr.write(f"\r  Fetched {len(all_items)} items…")
        sys.stderr.flush()

        if "next" not in links:
            break
        page += 1

    # Clear the progress line.
    sys.stderr.write("\r" + " " * 40 + "\r")
    sys.stderr.flush()

    return all_items
