"""Tests for ``sourcebot ask`` command."""

from __future__ import annotations

import json

from pytest_httpx import HTTPXMock

_CHAT_RESPONSE = {
    "answer": "Authentication works by validating JWT tokens.",
    "chatId": "abc-123",
    "chatUrl": "https://sb.test/chat/abc-123",
    "sources": [
        {"file": "src/auth.ts", "repo": "my-org/my-repo"},
    ],
}


class TestAskText:
    def test_missing_question_errors(self, invoke) -> None:
        result = invoke(["ask"])
        assert result.exit_code == 2

    def test_prints_answer(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_CHAT_RESPONSE)
        result = invoke(["ask", "How does auth work?"])
        assert result.exit_code == 0
        assert "Authentication works by validating JWT tokens." in result.output

    def test_shows_chat_url_on_stderr(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_CHAT_RESPONSE)
        result = invoke(["ask", "How does auth work?"])
        assert result.exit_code == 0
        assert "https://sb.test/chat/abc-123" in (result.output + result.stderr)


class TestAskBlocking:
    def test_basic_ask_json(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(method="POST", json=_CHAT_RESPONSE)
        result = invoke(["--json", "ask", "How does auth work?"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["answer"] == "Authentication works by validating JWT tokens."

    def test_ask_sends_correct_body(
        self,
        invoke,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(method="POST", json=_CHAT_RESPONSE)
        invoke(["--json", "ask", "How does auth work?"])

        request = httpx_mock.get_request()
        assert request is not None
        body = json.loads(request.content)
        assert body["query"] == "How does auth work?"

    def test_ask_with_repo_filter(
        self,
        invoke,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(method="POST", json=_CHAT_RESPONSE)
        invoke(
            [
                "--json",
                "ask",
                "How does auth work?",
                "--repo",
                "my-org/my-repo",
            ]
        )

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["repos"] == ["my-org/my-repo"]

    def test_ask_with_multiple_repos(
        self,
        invoke,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(method="POST", json=_CHAT_RESPONSE)
        invoke(
            [
                "--json",
                "ask",
                "Explain the schema",
                "--repo",
                "org/repo-a",
                "--repo",
                "org/repo-b",
            ]
        )

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["repos"] == ["org/repo-a", "org/repo-b"]

    def test_ask_with_model(
        self,
        invoke,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(method="POST", json=_CHAT_RESPONSE)
        invoke(
            [
                "--json",
                "ask",
                "Explain the schema",
                "--model",
                "anthropic/claude-sonnet-4-20250514",
            ]
        )

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert body["languageModel"] == {
            "provider": "anthropic",
            "model": "claude-sonnet-4-20250514",
        }

    def test_ask_model_without_slash_errors(self, invoke) -> None:
        result = invoke(["ask", "Explain the schema", "--model", "gpt-4"])
        assert result.exit_code == 2

    def test_list_models(self, invoke, httpx_mock: HTTPXMock) -> None:
        httpx_mock.add_response(
            method="GET",
            json=[
                {
                    "provider": "anthropic",
                    "model": "claude-sonnet-4-20250514",
                    "displayName": "Sonnet",
                },
                {"provider": "openai", "model": "gpt-4o"},
            ],
        )
        result = invoke(["ask", "--list-models"])
        assert result.exit_code == 0
        assert "anthropic/claude-sonnet-4-20250514" in result.output
        assert "openai/gpt-4o" in result.output
        assert "Sonnet" in result.output

    def test_list_models_json(self, invoke, httpx_mock: HTTPXMock) -> None:
        models = [{"provider": "anthropic", "model": "claude-sonnet-4-20250514"}]
        httpx_mock.add_response(method="GET", json=models)
        result = invoke(["--json", "ask", "--list-models"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data == models

    def test_ask_no_repos_omits_key(
        self,
        invoke,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(method="POST", json=_CHAT_RESPONSE)
        invoke(["--json", "ask", "What is this?"])

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert "repos" not in body

    def test_ask_no_model_omits_key(
        self,
        invoke,
        httpx_mock: HTTPXMock,
    ) -> None:
        httpx_mock.add_response(method="POST", json=_CHAT_RESPONSE)
        invoke(["--json", "ask", "What is this?"])

        request = httpx_mock.get_request()
        body = json.loads(request.content)
        assert "languageModel" not in body
