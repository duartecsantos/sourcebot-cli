"""Tests for ``sourcebot search`` command."""

from __future__ import annotations

import json

from pytest_httpx import HTTPXMock


class TestSearchCommand:
    def test_basic_search(self, invoke, httpx_mock: HTTPXMock, search_response) -> None:
        httpx_mock.add_response(method="POST", json=search_response)
        result = invoke(["search", "authenticate"])
        assert result.exit_code == 0
        assert "src/main.ts" in result.output

    def test_search_sends_correct_body(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        search_response,
    ) -> None:
        httpx_mock.add_response(method="POST", json=search_response)
        invoke(["search", "authenticate"])

        request = httpx_mock.get_request()
        assert request is not None
        body = json.loads(request.content)
        assert body["query"] == "authenticate"
        assert body["matches"] == 10000
        assert body["contextLines"] == 3
        assert body["whole"] is False
        assert body["isRegexEnabled"] is False
        assert body["isCaseSensitivityEnabled"] is False

    def test_search_json_output(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        search_response,
    ) -> None:
        httpx_mock.add_response(method="POST", json=search_response)
        result = invoke(["--json", "search", "authenticate"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "files" in data
        assert "stats" in data

    def test_search_with_regex_flag(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        search_response,
    ) -> None:
        httpx_mock.add_response(method="POST", json=search_response)
        invoke(["search", "--regex", "func.*Handler"])

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["isRegexEnabled"] is True

    def test_search_with_case_sensitive(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        search_response,
    ) -> None:
        httpx_mock.add_response(method="POST", json=search_response)
        invoke(["search", "--case-sensitive", "MyClass"])

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["isCaseSensitivityEnabled"] is True

    def test_search_with_repo_filter(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        search_response,
    ) -> None:
        httpx_mock.add_response(method="POST", json=search_response)
        invoke(["search", "--repo", "org/repo", "TODO"])

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["query"] == "repo:org/repo TODO"

    def test_search_with_lang_filter(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        search_response,
    ) -> None:
        httpx_mock.add_response(method="POST", json=search_response)
        invoke(["search", "--lang", "python", "def"])

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["query"] == "lang:python def"

    def test_search_with_file_filter(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        search_response,
    ) -> None:
        httpx_mock.add_response(method="POST", json=search_response)
        invoke(["search", "--file", "*.ts", "main"])

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["query"] == "file:*.ts main"

    def test_search_combined_filters(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        search_response,
    ) -> None:
        httpx_mock.add_response(method="POST", json=search_response)
        invoke(
            [
                "search",
                "--repo",
                "org/repo",
                "--lang",
                "go",
                "--file",
                "cmd/",
                "auth",
            ]
        )

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["query"] == "repo:org/repo lang:go file:cmd/ auth"

    def test_search_with_custom_matches(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        search_response,
    ) -> None:
        httpx_mock.add_response(method="POST", json=search_response)
        invoke(["search", "--matches", "50", "auth"])

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["matches"] == 50

    def test_search_with_context_lines(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        search_response,
    ) -> None:
        httpx_mock.add_response(method="POST", json=search_response)
        invoke(["search", "--context-lines", "10", "auth"])

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["contextLines"] == 10

    def test_search_empty_results(self, invoke, httpx_mock: HTTPXMock) -> None:
        empty = {
            "stats": {
                "actualMatchCount": 0,
                "totalMatchCount": 0,
                "duration": 5,
                "fileCount": 0,
                "filesSkipped": 0,
                "contentBytesLoaded": 0,
                "indexBytesLoaded": 0,
                "crashes": 0,
                "shardFilesConsidered": 0,
                "filesConsidered": 0,
                "filesLoaded": 0,
                "shardsScanned": 0,
                "shardsSkipped": 0,
                "shardsSkippedFilter": 0,
                "ngramMatches": 0,
                "ngramLookups": 0,
                "wait": 0,
                "matchTreeConstruction": 0,
                "matchTreeSearch": 0,
                "regexpsConsidered": 0,
                "flushReason": "done",
            },
            "files": [],
            "repositoryInfo": [],
            "isSearchExhaustive": True,
        }
        httpx_mock.add_response(method="POST", json=empty)
        result = invoke(["search", "nonexistent_xyz"])
        assert result.exit_code == 0
        assert "No results found" in result.output

    def test_search_empty_results_json(self, invoke, httpx_mock: HTTPXMock) -> None:
        empty = {"stats": {}, "files": [], "repositoryInfo": [], "isSearchExhaustive": True}
        httpx_mock.add_response(method="POST", json=empty)
        result = invoke(["--json", "search", "nonexistent_xyz"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["files"] == []

    # TODO: Add tests for streaming search (--stream / /api/stream_search).
    # Requires mocking SSE event streams (chunk, final, error event types).

    def test_search_server_error(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="POST",
            status_code=500,
            json={"message": "Search failed"},
        )
        result = invoke(["search", "broken"])
        assert result.exit_code != 0
        assert "Search failed" in result.stderr
