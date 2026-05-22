"""Tests for ``sourcebot version`` command."""

from __future__ import annotations

import json

from pytest_httpx import HTTPXMock


class TestVersion:
    def test_prints_server_version(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"version": "1.5.0"})
        result = invoke(["version"])
        assert result.exit_code == 0
        assert "server: 1.5.0 (http://test.local)" in result.output

    def test_json_output(self, invoke, httpx_mock: HTTPXMock) -> None:
        payload = {"version": "1.5.0"}
        httpx_mock.add_response(json=payload)
        result = invoke(["--json", "version"])
        assert result.exit_code == 0
        assert json.loads(result.output) == payload

    def test_includes_endpoint_in_output(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"version": "2.0.0-rc1"})
        result = invoke(["version"])
        assert result.exit_code == 0
        assert "http://test.local" in result.output

    def test_server_error(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(status_code=500, json={"message": "Internal error"})
        result = invoke(["version"])
        assert result.exit_code != 0
        assert "Internal error" in result.stderr

    def test_auth_error(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(status_code=401, json={"message": "Unauthorized"})
        result = invoke(["version"])
        assert result.exit_code != 0
        assert "Unauthorized" in result.stderr

    def test_json_preserves_extra_fields(self, invoke, httpx_mock: HTTPXMock) -> None:
        payload = {"version": "1.5.0", "commit": "abc123", "buildDate": "2026-01-01"}
        httpx_mock.add_response(json=payload)
        result = invoke(["--json", "version"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["commit"] == "abc123"
        assert data["buildDate"] == "2026-01-01"
