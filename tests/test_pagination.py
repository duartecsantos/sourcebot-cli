from __future__ import annotations

from typing import Any

from sourcebot_cli.pagination import auto_paginate, parse_link_header


class TestParseLinkHeader:
    def test_parses_single_rel(self) -> None:
        header = '<https://sb.io/api/repos?page=2>; rel="next"'
        result = parse_link_header(header)
        assert result == {"next": "https://sb.io/api/repos?page=2"}

    def test_parses_multiple_rels(self) -> None:
        header = (
            '<https://sb.io/api/repos?page=3>; rel="next", '
            '<https://sb.io/api/repos?page=1>; rel="prev"'
        )
        result = parse_link_header(header)
        assert result == {
            "next": "https://sb.io/api/repos?page=3",
            "prev": "https://sb.io/api/repos?page=1",
        }

    def test_returns_empty_dict_for_none(self) -> None:
        assert parse_link_header(None) == {}

    def test_returns_empty_dict_for_empty_string(self) -> None:
        assert parse_link_header("") == {}


class TestAutoPaginate:
    def test_follows_pages_until_no_next(self) -> None:
        pages: dict[int, tuple[list[Any], dict[str, str]]] = {
            1: (["a", "b"], {"next": "..."}),
            2: (["c", "d"], {"next": "..."}),
            3: (["e"], {}),
        }

        def fetch_page(page: int) -> tuple[list[Any], dict[str, str]]:
            return pages[page]

        result = auto_paginate(fetch_page)
        assert result == ["a", "b", "c", "d", "e"]

    def test_single_page(self) -> None:
        def fetch_page(page: int) -> tuple[list[Any], dict[str, str]]:
            return ([1, 2, 3], {})

        result = auto_paginate(fetch_page)
        assert result == [1, 2, 3]

    def test_concatenates_all_items(self) -> None:
        call_count = 0

        def fetch_page(page: int) -> tuple[list[Any], dict[str, str]]:
            nonlocal call_count
            call_count += 1
            if page <= 4:
                return ([page * 10], {"next": "..."})
            return ([page * 10], {})

        result = auto_paginate(fetch_page)
        assert result == [10, 20, 30, 40, 50]
        assert call_count == 5

    def test_respects_start_page(self) -> None:
        pages_fetched: list[int] = []

        def fetch_page(page: int) -> tuple[list[Any], dict[str, str]]:
            pages_fetched.append(page)
            if page < 5:
                return ([page], {"next": "..."})
            return ([page], {})

        result = auto_paginate(fetch_page, start_page=3)
        assert pages_fetched == [3, 4, 5]
        assert result == [3, 4, 5]
