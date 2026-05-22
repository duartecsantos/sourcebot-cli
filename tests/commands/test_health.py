"""Tests for ``sourcebot health`` command."""

from __future__ import annotations

import json

from pytest_httpx import HTTPXMock


class TestHealth:
    def test_healthy_server(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"status": "ok"})
        result = invoke(["health"])
        assert result.exit_code == 0
        assert result.output.strip() == "ok"

    def test_unhealthy_server(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"status": "degraded"})
        result = invoke(["health"])
        assert result.exit_code == 1
        assert "unhealthy: degraded" in result.stderr

    def test_unknown_status(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={})
        result = invoke(["health"])
        assert result.exit_code == 1
        assert "unhealthy: unknown" in result.stderr

    def test_json_output_healthy(self, invoke, httpx_mock: HTTPXMock) -> None:
        payload = {"status": "ok"}
        httpx_mock.add_response(json=payload)
        result = invoke(["--json", "health"])
        assert result.exit_code == 0
        assert json.loads(result.output) == payload

    def test_json_output_unhealthy(self, invoke, httpx_mock: HTTPXMock) -> None:
        payload = {"status": "error", "details": "db down"}
        httpx_mock.add_response(json=payload)
        result = invoke(["--json", "health"])
        assert result.exit_code == 0
        assert json.loads(result.output) == payload

    def test_server_error_propagates(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(status_code=500, json={"message": "Internal error"})
        result = invoke(["health"])
        assert result.exit_code != 0
        assert "Internal error" in result.stderr
