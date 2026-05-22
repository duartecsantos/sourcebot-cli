"""Tests for ``sourcebot config`` sub-commands."""

from __future__ import annotations

import json

from pytest_httpx import HTTPXMock


class TestConfigSet:
    def test_set_endpoint(self, invoke) -> None:
        result = invoke(["config", "set", "--endpoint", "https://sb.example.com"])
        assert result.exit_code == 0
        assert "Config saved" in result.output

    def test_set_token(self, invoke) -> None:
        result = invoke(["config", "set", "--token", "sk-abc123"])
        assert result.exit_code == 0
        assert "Config saved" in result.output

    def test_set_endpoint_and_token_verifies(
        self,
        invoke,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(
            method="GET",
            json={"status": "ok"},
        )
        httpx_mock.add_response(
            method="GET",
            json={"version": "1.2.3"},
        )
        result = invoke(
            [
                "config",
                "set",
                "--endpoint",
                "http://test.local",
                "--token",
                "sk-abc123",
            ]
        )
        assert result.exit_code == 0
        assert "Connected to" in result.output
        assert "1.2.3" in result.output

    def test_set_ca_bundle(self, invoke, tmp_path) -> None:
        ca_file = tmp_path / "ca.pem"
        ca_file.write_text("-----BEGIN CERTIFICATE-----\ntest\n-----END CERTIFICATE-----\n")
        result = invoke(["config", "set", "--ca-bundle", str(ca_file)])
        assert result.exit_code == 0
        assert "Config saved" in result.output

    def test_set_nothing_errors(self, invoke) -> None:
        result = invoke(["config", "set"])
        assert result.exit_code != 0
        assert "Nothing to set" in result.output

    def test_set_token_stdin(self, invoke) -> None:
        result = invoke(
            ["config", "set", "--token", "-"],
            input="sk-from-stdin\n",
        )
        assert result.exit_code == 0
        assert "Config saved" in result.output

    def test_set_token_stdin_empty(self, invoke) -> None:
        result = invoke(
            ["config", "set", "--token", "-"],
            input="\n",
        )
        assert result.exit_code != 0
        assert "no token provided" in result.output


class TestConfigGet:
    def test_get_text_output(self, invoke) -> None:
        # Pre-set a value so there's something to show.
        invoke(["config", "set", "--endpoint", "https://sb.example.com"])
        result = invoke(["config", "get"])
        assert result.exit_code == 0
        assert "endpoint:" in result.output

    def test_get_json_output(self, invoke) -> None:
        result = invoke(["--json", "config", "get"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "endpoint" in data
        assert "token" in data
        assert "ca_bundle" in data
        assert "insecure" in data

    def test_get_shows_masked_token(self, invoke) -> None:
        result = invoke(["config", "get"])
        assert result.exit_code == 0
        # The env sets SOURCEBOT_TOKEN=test-token, which should be masked.
        assert "token:" in result.output
        assert "test-token" not in result.output


class TestConfigPath:
    def test_path_output(self, invoke) -> None:
        result = invoke(["config", "path"])
        assert result.exit_code == 0
        # Should print a path ending with config.json.
        assert "config.json" in result.output.strip()
