"""Shared test fixtures for the sourcebot-cli test suite."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner

from sourcebot_cli.cli import cli


@pytest.fixture()
def runner() -> CliRunner:
    """Click CLI test runner with isolated filesystem."""
    return CliRunner()


@pytest.fixture()
def invoke(runner: CliRunner, tmp_path: Path):
    """Helper that invokes the CLI with a temporary config directory.

    Returns a callable: ``invoke(args, env=None) -> Result``.
    """
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    config_file = config_dir / "config.json"

    def _invoke(
        args: list[str],
        *,
        env: dict[str, str] | None = None,
        input: str | None = None,
    ):
        base_env = {
            "SOURCEBOT_CONFIG_PATH": str(config_file),
            "SOURCEBOT_ENDPOINT": "http://test.local",
            "SOURCEBOT_TOKEN": "test-token",
            "NO_COLOR": "1",
        }
        if env:
            base_env.update(env)
        return runner.invoke(
            cli,
            args,
            env=base_env,
            catch_exceptions=False,
            input=input,
        )

    return _invoke


# ---------------------------------------------------------------------------
# Sample API response fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def search_response() -> dict[str, Any]:
    return {
        "stats": {
            "actualMatchCount": 2,
            "totalMatchCount": 2,
            "duration": 42,
            "fileCount": 1,
            "filesSkipped": 0,
            "contentBytesLoaded": 1024,
            "indexBytesLoaded": 512,
            "crashes": 0,
            "shardFilesConsidered": 10,
            "filesConsidered": 5,
            "filesLoaded": 1,
            "shardsScanned": 2,
            "shardsSkipped": 0,
            "shardsSkippedFilter": 0,
            "ngramMatches": 3,
            "ngramLookups": 10,
            "wait": 1,
            "matchTreeConstruction": 0,
            "matchTreeSearch": 0,
            "regexpsConsidered": 1,
            "flushReason": "done",
        },
        "files": [
            {
                "fileName": {"text": "src/main.ts", "matchRanges": []},
                "webUrl": "/repo/src/main.ts",
                "repository": "my-org/my-repo",
                "repositoryId": 1,
                "language": "TypeScript",
                "chunks": [
                    {
                        "content": (
                            "const x = authenticate(user);\nif (!x) { throw new Error(); }"
                        ),
                        "matchRanges": [
                            {
                                "start": {
                                    "byteOffset": 0,
                                    "lineNumber": 10,
                                    "column": 10,
                                },
                                "end": {
                                    "byteOffset": 12,
                                    "lineNumber": 10,
                                    "column": 22,
                                },
                            }
                        ],
                        "contentStart": {
                            "byteOffset": 0,
                            "lineNumber": 10,
                            "column": 0,
                        },
                    }
                ],
                "branches": ["main"],
            }
        ],
        "repositoryInfo": [{"id": 1, "codeHostType": "github", "name": "my-org/my-repo"}],
        "isSearchExhaustive": True,
    }


@pytest.fixture()
def repos_response() -> list[dict[str, Any]]:
    return [
        {
            "codeHostType": "github",
            "repoId": 1,
            "repoName": "my-org/my-repo",
            "webUrl": "/repo",
            "defaultBranch": "main",
            "isFork": False,
            "isArchived": False,
        },
        {
            "codeHostType": "gitlab",
            "repoId": 2,
            "repoName": "team/service",
            "webUrl": "/repo2",
            "defaultBranch": "develop",
            "isFork": True,
            "isArchived": False,
        },
    ]


@pytest.fixture()
def commit_response() -> dict[str, Any]:
    return {
        "hash": "abc123def456789",
        "date": "2026-05-18T10:00:00Z",
        "message": "Fix authentication bug",
        "refs": "main",
        "body": "Detailed description.",
        "authorName": "Alice",
        "authorEmail": "alice@example.com",
        "parents": ["parent123"],
    }
