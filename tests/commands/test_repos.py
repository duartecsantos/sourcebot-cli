"""Tests for ``sourcebot repos`` command group."""

from __future__ import annotations

import json

from pytest_httpx import HTTPXMock


class TestReposList:
    def test_list_repos(self, invoke, httpx_mock: HTTPXMock, repos_response) -> None:
        httpx_mock.add_response(json=repos_response)
        result = invoke(["repos", "list"])
        assert result.exit_code == 0
        assert "my-org/my-repo" in result.output
        assert "team/service" in result.output

    def test_list_repos_json(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        repos_response,
    ) -> None:
        httpx_mock.add_response(json=repos_response)
        result = invoke(["--json", "repos", "list"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert len(data) == 2
        assert data[0]["repoName"] == "my-org/my-repo"

    def test_list_with_query_filter(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=[{"repoName": "my-org/my-repo", "repoId": 1}])
        result = invoke(["repos", "list", "--query", "my-org"])
        assert result.exit_code == 0

        request = httpx_mock.get_request()
        assert request is not None
        assert request.url.params["query"] == "my-org"

    def test_list_with_sort_and_direction(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=[])
        result = invoke(["repos", "list", "--sort", "pushed", "--direction", "desc"])
        assert result.exit_code == 0

        request = httpx_mock.get_request()
        assert request is not None
        assert request.url.params["sort"] == "pushed"
        assert request.url.params["direction"] == "desc"

    def test_list_with_pagination_params(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=[])
        result = invoke(["repos", "list", "--page", "3", "--per-page", "50"])
        assert result.exit_code == 0

        request = httpx_mock.get_request()
        assert request is not None
        assert request.url.params["page"] == "3"
        assert request.url.params["perPage"] == "50"

    def test_list_empty_result(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=[])
        result = invoke(["repos", "list"])
        assert result.exit_code == 0


class TestReposShow:
    def test_show_existing_repo(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        repos_response,
    ) -> None:
        httpx_mock.add_response(json=repos_response)
        result = invoke(["repos", "show", "my-org/my-repo"])
        assert result.exit_code == 0
        assert "my-org/my-repo" in result.output
        assert "github" in result.output

    def test_show_repo_json(
        self,
        invoke,
        httpx_mock: HTTPXMock,
        repos_response,
    ) -> None:
        httpx_mock.add_response(json=repos_response)
        result = invoke(["--json", "repos", "show", "my-org/my-repo"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["repoName"] == "my-org/my-repo"
        assert data["codeHostType"] == "github"

    def test_show_repo_not_found(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=[])
        result = invoke(["repos", "show", "nonexistent/repo"])
        assert result.exit_code == 4
        assert "Repository not found" in result.stderr

    def test_show_prints_detail_fields(self, invoke, httpx_mock: HTTPXMock) -> None:
        repo = {
            "codeHostType": "github",
            "repoId": 1,
            "repoName": "org/repo",
            "webUrl": "/repo",
            "defaultBranch": "main",
            "isFork": False,
            "isArchived": True,
        }
        httpx_mock.add_response(json=[repo])
        result = invoke(["repos", "show", "org/repo"])
        assert result.exit_code == 0
        assert "main" in result.output
        assert "True" in result.output  # isArchived
