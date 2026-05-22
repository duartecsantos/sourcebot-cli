"""Tests for ``sourcebot commits`` commands (list, show, diff, authors)."""

from __future__ import annotations

import json

from pytest_httpx import HTTPXMock

# ---------------------------------------------------------------------------
# Sample responses
# ---------------------------------------------------------------------------

_COMMITS_LIST = [
    {
        "hash": "abc123def456789",
        "date": "2026-05-18T10:00:00Z",
        "message": "Fix authentication bug",
        "refs": "main",
        "authorName": "Alice",
        "authorEmail": "alice@example.com",
    },
    {
        "hash": "def456789abc123",
        "date": "2026-05-17T08:00:00Z",
        "message": "Add logging middleware",
        "refs": "",
        "authorName": "Bob",
        "authorEmail": "bob@example.com",
    },
]

_COMMIT_DETAIL = {
    "hash": "abc123def456789",
    "date": "2026-05-18T10:00:00Z",
    "message": "Fix authentication bug",
    "refs": "main",
    "body": "Detailed description of the fix.",
    "authorName": "Alice",
    "authorEmail": "alice@example.com",
    "parents": ["parent123abc"],
}

_DIFF_RESPONSE = {
    "files": [
        {
            "oldPath": "src/auth.py",
            "newPath": "src/auth.py",
            "hunks": [
                {
                    "oldRange": {"start": 10, "lines": 3},
                    "newRange": {"start": 10, "lines": 5},
                    "heading": "def authenticate",
                    "body": (
                        " def authenticate(user):\n-    return False\n"
                        "+    token = get_token(user)\n+    if not token:\n"
                        "+        return False\n+    return validate(token)"
                    ),
                }
            ],
        }
    ],
}

_AUTHORS_RESPONSE = [
    {"name": "Alice", "email": "alice@example.com", "commitCount": 42},
    {"name": "Bob", "email": "bob@example.com", "commitCount": 17},
]


class TestCommitsList:
    def test_basic_list(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_COMMITS_LIST)
        result = invoke(["commits", "list", "my-org/my-repo"])
        assert result.exit_code == 0
        assert "Alice" in result.output
        assert "Fix authentication bug" in result.output

    def test_list_sends_params(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_COMMITS_LIST)
        result = invoke(["commits", "list", "my-org/my-repo", "--author", "alice"])
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        assert request.url.params["repo"] == "my-org/my-repo"
        assert request.url.params["author"] == "alice"

    def test_list_with_filters(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_COMMITS_LIST)
        result = invoke(
            [
                "commits",
                "list",
                "my-org/my-repo",
                "--since",
                "2026-05-01",
                "--until",
                "2026-05-20",
                "--ref",
                "develop",
                "--path",
                "src/",
            ]
        )
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        assert request.url.params["since"] == "2026-05-01"
        assert request.url.params["until"] == "2026-05-20"
        assert request.url.params["ref"] == "develop"
        assert request.url.params["path"] == "src/"

    def test_list_json_output(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_COMMITS_LIST)
        result = invoke(["--json", "commits", "list", "my-org/my-repo"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert len(data) == 2
        assert data[0]["hash"] == "abc123def456789"

    def test_list_empty(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=[])
        result = invoke(["commits", "list", "my-org/my-repo"])
        assert result.exit_code == 0
        assert "No commits found" in result.output


class TestCommitsShow:
    def test_show_commit(self, invoke, commit_response, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=commit_response)
        result = invoke(["commits", "show", "my-org/my-repo", "abc1234"])
        assert result.exit_code == 0
        assert "Fix authentication bug" in result.output
        assert "Alice" in result.output

    def test_show_sends_params(
        self,
        invoke,
        commit_response,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(json=commit_response)
        result = invoke(["commits", "show", "my-org/my-repo", "abc1234"])
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        assert request.url.params["repo"] == "my-org/my-repo"
        assert request.url.params["ref"] == "abc1234"

    def test_show_json_output(
        self,
        invoke,
        commit_response,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(json=commit_response)
        result = invoke(["--json", "commits", "show", "my-org/my-repo", "abc1234"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["authorName"] == "Alice"
        assert data["hash"] == "abc123def456789"


class TestCommitsDiff:
    def test_basic_diff(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_DIFF_RESPONSE)
        result = invoke(["commits", "diff", "my-org/my-repo", "main", "feature/branch"])
        assert result.exit_code == 0
        assert "src/auth.py" in result.output

    def test_diff_sends_params(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_DIFF_RESPONSE)
        result = invoke(["commits", "diff", "my-org/my-repo", "main", "feature/branch"])
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        assert request.url.params["repo"] == "my-org/my-repo"
        assert request.url.params["base"] == "main"
        assert request.url.params["head"] == "feature/branch"

    def test_diff_with_path_filter(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_DIFF_RESPONSE)
        result = invoke(
            [
                "commits",
                "diff",
                "my-org/my-repo",
                "main",
                "feature/branch",
                "--path",
                "src/auth.py",
            ]
        )
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        assert request.url.params["path"] == "src/auth.py"

    def test_diff_json_output(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_DIFF_RESPONSE)
        result = invoke(
            [
                "--json",
                "commits",
                "diff",
                "my-org/my-repo",
                "main",
                "feature",
            ]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert len(data["files"]) == 1
        assert data["files"][0]["oldPath"] == "src/auth.py"

    def test_diff_empty(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"files": []})
        result = invoke(["commits", "diff", "my-org/my-repo", "main", "main"])
        assert result.exit_code == 0
        assert "No changes" in result.output


class TestCommitsAuthors:
    def test_basic_authors(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_AUTHORS_RESPONSE)
        result = invoke(["commits", "authors", "my-org/my-repo"])
        assert result.exit_code == 0
        assert "Alice" in result.output
        assert "42" in result.output

    def test_authors_sends_params(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_AUTHORS_RESPONSE)
        result = invoke(
            [
                "commits",
                "authors",
                "my-org/my-repo",
                "--ref",
                "develop",
                "--path",
                "src/",
            ]
        )
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        assert request.url.params["repo"] == "my-org/my-repo"
        assert request.url.params["ref"] == "develop"
        assert request.url.params["path"] == "src/"

    def test_authors_empty(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=[])
        result = invoke(["commits", "authors", "my-org/my-repo"])
        assert result.exit_code == 0

    def test_authors_json_output(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_AUTHORS_RESPONSE)
        result = invoke(["--json", "commits", "authors", "my-org/my-repo"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert len(data) == 2
        assert data[0]["commitCount"] == 42
