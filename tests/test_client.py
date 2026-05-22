from __future__ import annotations

from unittest.mock import MagicMock

import httpx
import pytest
from pytest_httpx import HTTPXMock

from sourcebot_cli.client import SourceBotClient
from sourcebot_cli.config import Config
from sourcebot_cli.errors import ApiError, AuthError


def _make_config(
    endpoint: str = "https://sb.test",
    token: str | None = "tok-secret-1234",
    *,
    ca_bundle: str | None = None,
    insecure: bool = False,
) -> Config:
    return Config(endpoint=endpoint, token=token, ca_bundle=ca_bundle, insecure=insecure)


class TestClientHeaders:
    def test_sends_authorization_header(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"ok": True})
        client = SourceBotClient(_make_config())
        try:
            client.get("/api/repos")
        finally:
            client.close()

        request = httpx_mock.get_request()
        assert request is not None
        assert request.headers["authorization"] == "Bearer tok-secret-1234"

    def test_sends_user_agent_header(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"ok": True})
        client = SourceBotClient(_make_config())
        try:
            client.get("/api/repos")
        finally:
            client.close()

        request = httpx_mock.get_request()
        assert request is not None
        assert request.headers["user-agent"] == "sourcebot-cli"

    def test_no_auth_header_when_token_is_none(self, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(json={"ok": True})
        client = SourceBotClient(_make_config(token=None))
        try:
            client.get("/api/repos")
        finally:
            client.close()

        request = httpx_mock.get_request()
        assert request is not None
        assert "authorization" not in request.headers


class TestClientSSLVerify:
    def test_insecure_creates_client(self) -> None:
        """Client should construct without error when insecure=True."""
        client = SourceBotClient(_make_config(insecure=True))
        client.close()

    def test_ca_bundle_creates_client(self, tmp_path) -> None:
        """Client should construct without error when ca_bundle is set."""
        # Generate a self-signed cert so ssl.create_default_context accepts it.
        import subprocess

        cert_file = tmp_path / "ca.pem"
        subprocess.run(  # noqa: S603
            [  # noqa: S607
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-keyout",
                str(tmp_path / "key.pem"),
                "-out",
                str(cert_file),
                "-days",
                "1",
                "-nodes",
                "-subj",
                "/CN=test",
            ],
            check=True,
            capture_output=True,
        )
        client = SourceBotClient(_make_config(ca_bundle=str(cert_file)))
        client.close()

    def test_insecure_takes_precedence_over_ca_bundle(self) -> None:
        """When both are set, insecure should win (verify=False)."""
        # ca_bundle path doesn't need to exist because insecure skips it.
        client = SourceBotClient(_make_config(insecure=True, ca_bundle="/nonexistent/ca.pem"))
        client.close()


class TestRaiseForStatus:
    def test_raises_auth_error_on_401(self) -> None:
        response = httpx.Response(
            status_code=401,
            json={"message": "Unauthorized"},
            request=httpx.Request("GET", "https://sb.test/api"),
        )
        with pytest.raises(AuthError, match="Unauthorized"):
            SourceBotClient._raise_for_status(response)

    def test_raises_auth_error_on_403(self) -> None:
        response = httpx.Response(
            status_code=403,
            json={"message": "Forbidden"},
            request=httpx.Request("GET", "https://sb.test/api"),
        )
        with pytest.raises(AuthError, match="Forbidden"):
            SourceBotClient._raise_for_status(response)

    def test_raises_api_error_on_other_errors(self) -> None:
        response = httpx.Response(
            status_code=500,
            json={"message": "Internal error"},
            request=httpx.Request("GET", "https://sb.test/api"),
        )
        with pytest.raises(ApiError, match="Internal error") as exc_info:
            SourceBotClient._raise_for_status(response)
        assert exc_info.value.status_code == 500

    def test_parses_structured_error_body(self) -> None:
        response = httpx.Response(
            status_code=422,
            json={"message": "Validation failed", "errorCode": "INVALID_QUERY"},
            request=httpx.Request("POST", "https://sb.test/api/search"),
        )
        with pytest.raises(ApiError) as exc_info:
            SourceBotClient._raise_for_status(response)
        assert str(exc_info.value) == "Validation failed"
        assert exc_info.value.error_code == "INVALID_QUERY"
        assert exc_info.value.status_code == 422

    def test_handles_non_json_error_body(self) -> None:
        response = httpx.Response(
            status_code=502,
            text="Bad Gateway",
            request=httpx.Request("GET", "https://sb.test/api"),
        )
        with pytest.raises(ApiError, match="HTTP 502") as exc_info:
            SourceBotClient._raise_for_status(response)
        assert exc_info.value.status_code == 502

    def test_no_error_on_success(self) -> None:
        response = httpx.Response(
            status_code=200,
            json={"ok": True},
            request=httpx.Request("GET", "https://sb.test/api"),
        )
        # Should not raise.
        SourceBotClient._raise_for_status(response)


class TestParseSSE:
    @staticmethod
    def _make_response(*chunks: str) -> httpx.Response:
        """Build a mock response that yields the given text chunks."""
        response = MagicMock(spec=httpx.Response)
        response.iter_text.return_value = iter(chunks)
        return response

    def test_parses_sse_messages(self) -> None:
        response = self._make_response(
            'data: {"type": "match", "id": 1}\n\n',
            'data: {"type": "match", "id": 2}\n\n',
        )
        results = list(SourceBotClient._parse_sse(response))
        assert results == [
            {"type": "match", "id": 1},
            {"type": "match", "id": 2},
        ]

    def test_stops_on_done_sentinel(self) -> None:
        response = self._make_response(
            'data: {"type": "match", "id": 1}\n\n',
            "data: [DONE]\n\n",
            'data: {"type": "match", "id": 99}\n\n',
        )
        results = list(SourceBotClient._parse_sse(response))
        assert results == [{"type": "match", "id": 1}]

    def test_handles_split_chunks(self) -> None:
        # SSE message split across two chunks.
        response = self._make_response(
            'data: {"type"',
            ': "match", "id": 1}\n\n',
        )
        results = list(SourceBotClient._parse_sse(response))
        assert results == [{"type": "match", "id": 1}]

    def test_skips_empty_messages(self) -> None:
        response = self._make_response(
            "\n\n",
            'data: {"id": 1}\n\n',
            "\n\n",
        )
        results = list(SourceBotClient._parse_sse(response))
        assert results == [{"id": 1}]

    def test_empty_stream(self) -> None:
        response = self._make_response()
        results = list(SourceBotClient._parse_sse(response))
        assert results == []
