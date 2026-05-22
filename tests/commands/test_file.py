"""Tests for ``sourcebot file`` commands (read, tree, blame)."""

from __future__ import annotations

import json

from pytest_httpx import HTTPXMock

# ---------------------------------------------------------------------------
# Sample responses
# ---------------------------------------------------------------------------

_SOURCE_RESPONSE = {
    "source": "import os\nimport sys\n\ndef main():\n    print('hello')\n",
    "language": "Python",
    "path": "src/main.py",
    "repo": "my-org/my-repo",
    "webUrl": "/repo/src/main.py",
}

_TREE_RESPONSE = {
    "tree": {
        "name": "",
        "type": "tree",
        "children": [
            {
                "name": "src",
                "type": "tree",
                "children": [
                    {"name": "main.py", "type": "blob", "children": []},
                    {"name": "utils.py", "type": "blob", "children": []},
                ],
            },
            {"name": "README.md", "type": "blob", "children": []},
        ],
    },
}

_BLAME_RESPONSE = {
    "ranges": [
        {"hash": "abc123def456", "startLine": 1, "lineCount": 2},
        {"hash": "789xyz000111", "startLine": 3, "lineCount": 1},
    ],
    "commits": {
        "abc123def456": {
            "authorName": "Alice",
            "date": "2026-05-10T12:00:00Z",
            "message": "Initial commit",
        },
        "789xyz000111": {
            "authorName": "Bob",
            "date": "2026-05-15T09:30:00Z",
            "message": "Add feature",
        },
    },
}


class TestFileRead:
    def test_basic_read(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_SOURCE_RESPONSE)
        result = invoke(["file", "read", "my-org/my-repo", "src/main.py"])
        assert result.exit_code == 0
        assert "import os" in result.output
        assert "def main():" in result.output
        request = httpx_mock.get_request()
        assert request.url.params["repo"] == "my-org/my-repo"
        assert request.url.params["path"] == "src/main.py"

    def test_read_shows_line_numbers_by_default(
        self,
        invoke,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(json=_SOURCE_RESPONSE)
        result = invoke(["file", "read", "my-org/my-repo", "src/main.py"])
        assert result.exit_code == 0
        assert "1| import os" in result.output

    def test_read_no_line_numbers(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_SOURCE_RESPONSE)
        result = invoke(
            [
                "file",
                "read",
                "my-org/my-repo",
                "src/main.py",
                "--no-line-numbers",
            ]
        )
        assert result.exit_code == 0
        assert "1|" not in result.output
        assert "import os" in result.output

    def test_read_with_ref(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_SOURCE_RESPONSE)
        result = invoke(
            [
                "file",
                "read",
                "my-org/my-repo",
                "src/main.py",
                "--ref",
                "v2.0",
            ]
        )
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        assert request.url.params["ref"] == "v2.0"

    def test_read_with_range(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_SOURCE_RESPONSE)
        result = invoke(
            [
                "file",
                "read",
                "my-org/my-repo",
                "src/main.py",
                "--range",
                "2:4",
            ]
        )
        assert result.exit_code == 0
        # Should only show lines 2-4, not line 1
        assert "import os" not in result.output
        assert "import sys" in result.output

    def test_read_invalid_range_non_numeric(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_SOURCE_RESPONSE)
        result = invoke(
            [
                "file",
                "read",
                "my-org/my-repo",
                "src/main.py",
                "--range",
                "abc:def",
            ]
        )
        assert result.exit_code != 0

    def test_read_invalid_range_format(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_SOURCE_RESPONSE)
        result = invoke(
            [
                "file",
                "read",
                "my-org/my-repo",
                "src/main.py",
                "--range",
                "10",
            ]
        )
        assert result.exit_code != 0

    def test_read_empty_file(self, invoke, httpx_mock: HTTPXMock) -> None:
        empty_source = {
            "source": "",
            "language": "Python",
            "path": "empty.py",
            "repo": "my-org/my-repo",
            "webUrl": "/repo/empty.py",
        }
        httpx_mock.add_response(json=empty_source)
        result = invoke(["file", "read", "my-org/my-repo", "empty.py"])
        assert result.exit_code == 0

    def test_read_json_output(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_SOURCE_RESPONSE)
        result = invoke(["--json", "file", "read", "my-org/my-repo", "src/main.py"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["language"] == "Python"
        assert "import os" in data["source"]


class TestFileTree:
    def test_basic_tree(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_TREE_RESPONSE)
        result = invoke(["file", "tree", "my-org/my-repo"])
        assert result.exit_code == 0
        assert "src" in result.output
        assert "README.md" in result.output

    def test_tree_sends_correct_body(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_TREE_RESPONSE)
        result = invoke(["file", "tree", "my-org/my-repo", "src/"])
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["repoName"] == "my-org/my-repo"
        assert body["paths"] == ["src/"]

    def test_tree_with_ref(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_TREE_RESPONSE)
        result = invoke(["file", "tree", "my-org/my-repo", "--ref", "develop"])
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["revisionName"] == "develop"

    def test_tree_default_ref_is_head(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_TREE_RESPONSE)
        result = invoke(["file", "tree", "my-org/my-repo"])
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["revisionName"] == "HEAD"

    def test_tree_empty_directory(self, invoke, httpx_mock: HTTPXMock) -> None:
        empty_tree = {"tree": {"name": "", "type": "tree", "children": []}}
        httpx_mock.add_response(method="POST", json=empty_tree)
        result = invoke(["file", "tree", "my-org/my-repo"])
        assert result.exit_code == 0

    def test_tree_json_output(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_TREE_RESPONSE)
        result = invoke(["--json", "file", "tree", "my-org/my-repo"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "tree" in data
        assert data["tree"]["children"][0]["name"] == "src"


class TestFileBlame:
    def test_basic_blame(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_BLAME_RESPONSE)
        result = invoke(["file", "blame", "my-org/my-repo", "src/main.py"])
        assert result.exit_code == 0
        assert "abc123de" in result.output
        assert "Alice" in result.output
        request = httpx_mock.get_request()
        assert request.url.params["repo"] == "my-org/my-repo"
        assert request.url.params["path"] == "src/main.py"

    def test_blame_with_ref(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_BLAME_RESPONSE)
        result = invoke(
            [
                "file",
                "blame",
                "my-org/my-repo",
                "src/main.py",
                "--ref",
                "v2.0",
            ]
        )
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        assert request.url.params["ref"] == "v2.0"

    def test_blame_shows_multiple_authors(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_BLAME_RESPONSE)
        result = invoke(["file", "blame", "my-org/my-repo", "src/main.py"])
        assert result.exit_code == 0
        assert "Alice" in result.output
        assert "Bob" in result.output

    def test_blame_empty_ranges(self, invoke, httpx_mock: HTTPXMock) -> None:
        empty_blame = {"ranges": [], "commits": {}}
        httpx_mock.add_response(json=empty_blame)
        result = invoke(["file", "blame", "my-org/my-repo", "new_file.py"])
        assert result.exit_code == 0

    def test_blame_json_output(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=_BLAME_RESPONSE)
        result = invoke(["--json", "file", "blame", "my-org/my-repo", "src/main.py"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert len(data["ranges"]) == 2
        assert "abc123def456" in data["commits"]
