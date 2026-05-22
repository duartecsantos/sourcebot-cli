"""Tests for ``sourcebot symbols`` commands (definitions, references)."""

from __future__ import annotations

import json

from pytest_httpx import HTTPXMock

# ---------------------------------------------------------------------------
# Sample responses
# ---------------------------------------------------------------------------

_SYMBOLS_RESPONSE = {
    "files": [
        {
            "fileName": "src/auth.ts",
            "repository": "my-org/my-repo",
            "language": "TypeScript",
            "webUrl": "/repo/src/auth.ts",
            "matches": [
                {
                    "lineContent": ("export function authenticate(user: User): boolean {"),
                    "range": {
                        "start": {"lineNumber": 15},
                        "end": {"lineNumber": 15},
                    },
                },
            ],
        },
        {
            "fileName": "src/middleware.ts",
            "repository": "my-org/my-repo",
            "language": "TypeScript",
            "webUrl": "/repo/src/middleware.ts",
            "matches": [
                {
                    "lineContent": "  const result = authenticate(req.user);",
                    "range": {
                        "start": {"lineNumber": 42},
                        "end": {"lineNumber": 42},
                    },
                },
            ],
        },
    ],
    "stats": {"matchCount": 2},
}

_EMPTY_RESPONSE = {
    "files": [],
    "stats": {"matchCount": 0},
}


class TestSymbolDefinitions:
    def test_basic_definitions(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_SYMBOLS_RESPONSE)
        result = invoke(["symbols", "definitions", "authenticate"])
        assert result.exit_code == 0
        assert "authenticate" in result.output
        assert "src/auth.ts" in result.output

    def test_definitions_sends_correct_body(
        self,
        invoke,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(method="POST", json=_SYMBOLS_RESPONSE)
        result = invoke(["symbols", "definitions", "authenticate"])
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["symbolName"] == "authenticate"
        assert "repoName" not in body

    def test_definitions_with_repo_filter(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_SYMBOLS_RESPONSE)
        result = invoke(
            [
                "symbols",
                "definitions",
                "authenticate",
                "--repo",
                "my-org/my-repo",
            ]
        )
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["repoName"] == "my-org/my-repo"

    def test_definitions_with_lang_filter(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_SYMBOLS_RESPONSE)
        result = invoke(
            [
                "symbols",
                "definitions",
                "authenticate",
                "--lang",
                "TypeScript",
            ]
        )
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["language"] == "TypeScript"

    def test_definitions_with_rev_filter(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_SYMBOLS_RESPONSE)
        result = invoke(["symbols", "definitions", "authenticate", "--rev", "v2.0"])
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["revisionName"] == "v2.0"

    def test_definitions_json_output(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_SYMBOLS_RESPONSE)
        result = invoke(["--json", "symbols", "definitions", "authenticate"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["stats"]["matchCount"] == 2
        assert len(data["files"]) == 2

    def test_definitions_empty(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_EMPTY_RESPONSE)
        result = invoke(["symbols", "definitions", "nonexistent"])
        assert result.exit_code == 0
        assert "No results found" in result.output

    def test_definitions_shows_match_count(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_SYMBOLS_RESPONSE)
        result = invoke(["symbols", "definitions", "authenticate"])
        assert result.exit_code == 0
        assert "2 matches" in result.output


class TestSymbolReferences:
    def test_basic_references(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_SYMBOLS_RESPONSE)
        result = invoke(["symbols", "references", "authenticate"])
        assert result.exit_code == 0
        assert "authenticate" in result.output
        assert "src/middleware.ts" in result.output

    def test_references_sends_correct_body(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_SYMBOLS_RESPONSE)
        result = invoke(
            [
                "symbols",
                "references",
                "authenticate",
                "--repo",
                "my-org/my-repo",
                "--lang",
                "TypeScript",
            ]
        )
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["symbolName"] == "authenticate"
        assert body["repoName"] == "my-org/my-repo"
        assert body["language"] == "TypeScript"

    def test_references_empty(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_EMPTY_RESPONSE)
        result = invoke(["symbols", "references", "nonexistent"])
        assert result.exit_code == 0
        assert "No results found" in result.output

    def test_references_json_output(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_SYMBOLS_RESPONSE)
        result = invoke(["--json", "symbols", "references", "authenticate"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["stats"]["matchCount"] == 2
