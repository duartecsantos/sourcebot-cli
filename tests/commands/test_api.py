"""Tests for ``sourcebot api`` command (raw passthrough)."""

from __future__ import annotations

import json

from pytest_httpx import HTTPXMock


class TestApiGet:
    def test_basic_get(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"status": "ok"})
        result = invoke(["api", "GET", "/api/health"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["status"] == "ok"

    def test_get_with_query_params(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json=[{"repoName": "my-org/my-repo"}])
        result = invoke(
            [
                "api",
                "GET",
                "/api/repos",
                "-q",
                "page=1",
                "-q",
                "perPage=10",
            ]
        )
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        assert request.url.params["page"] == "1"
        assert request.url.params["perPage"] == "10"


class TestApiPost:
    def test_post_with_json_body(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="POST",
            json={"files": [], "stats": {"matchCount": 0}},
        )
        result = invoke(
            [
                "api",
                "POST",
                "/api/search",
                '{"query": "TODO", "matches": 10}',
            ]
        )
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["query"] == "TODO"
        assert body["matches"] == 10

    def test_post_no_body(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json={"refreshed": True})
        result = invoke(["api", "POST", "/api/refresh"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["refreshed"] is True


class TestApiHeaders:
    def test_custom_headers(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"status": "ok"})
        result = invoke(
            [
                "api",
                "GET",
                "/api/health",
                "-H",
                "X-Custom-Header: my-value",
                "-H",
                "Accept: application/xml",
            ]
        )
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        assert request.headers["x-custom-header"] == "my-value"
        assert request.headers["accept"] == "application/xml"


class TestApiMethods:
    def test_put_request(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="PUT", json={"updated": True})
        result = invoke(["api", "PUT", "/api/settings", '{"theme": "dark"}'])
        assert result.exit_code == 0
        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["theme"] == "dark"

    def test_patch_request(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="PATCH", json={"patched": True})
        result = invoke(["api", "PATCH", "/api/settings", '{"key": "value"}'])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["patched"] is True

    def test_delete_request(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="DELETE", json={"deleted": True})
        result = invoke(["api", "DELETE", "/api/cache"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["deleted"] is True


class TestApiErrors:
    def test_invalid_json_body(self, invoke, httpx_mock: HTTPXMock) -> None:
        result = invoke(["api", "POST", "/api/search", "{broken"])
        assert result.exit_code != 0
        assert "Invalid JSON body" in result.output or "Invalid JSON body" in (result.stderr or "")

    def test_invalid_header_format(self, invoke, httpx_mock: HTTPXMock) -> None:
        result = invoke(["api", "GET", "/api/health", "-H", "no-colon"])
        assert result.exit_code != 0

    def test_invalid_query_format(self, invoke, httpx_mock: HTTPXMock) -> None:
        result = invoke(["api", "GET", "/api/health", "-q", "no-equals"])
        assert result.exit_code != 0


class TestApiOutput:
    def test_outputs_json(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"status": "ok", "version": "1.2.3"})
        result = invoke(["api", "GET", "/api/health"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["version"] == "1.2.3"

    def test_case_insensitive_method(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"status": "ok"})
        result = invoke(["api", "get", "/api/health"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["status"] == "ok"
