"""Tests for sourcebot_cli.formatters.commits."""

from __future__ import annotations

import click
from click.testing import CliRunner

from sourcebot_cli.formatters.commits import (
    format_commit_detail,
    format_commit_list,
    format_repos_list,
)


def _capture(fn, *args, **kwargs):
    """Run a formatter inside a Click context and capture stdout."""
    runner = CliRunner()

    @click.command()
    def cmd():
        fn(*args, **kwargs)

    result = runner.invoke(cmd)
    return result.output


class TestFormatCommitList:
    """Tests for format_commit_list."""

    def test_empty_list(self):
        output = _capture(format_commit_list, [])
        assert "No commits found." in output

    def test_single_commit(self):
        data = [
            {
                "hash": "abcdef1234567890",
                "date": "2025-03-15T12:00:00Z",
                "authorName": "Alice",
                "message": "Fix the thing",
                "refs": "",
            }
        ]
        output = _capture(format_commit_list, data)
        assert "abcdef12" in output
        assert "2025-03-15" in output
        assert "Alice" in output
        assert "Fix the thing" in output

    def test_commit_with_refs(self):
        data = [
            {
                "hash": "1111222233334444",
                "date": "2025-01-01",
                "authorName": "Bob",
                "message": "release",
                "refs": "HEAD -> main, tag: v1.0",
            }
        ]
        output = _capture(format_commit_list, data)
        assert "HEAD -> main, tag: v1.0" in output

    def test_multiple_commits(self):
        data = [
            {
                "hash": "aaaa" * 4,
                "date": "2025-01-01",
                "authorName": "A",
                "message": "first",
                "refs": "",
            },
            {
                "hash": "bbbb" * 4,
                "date": "2025-01-02",
                "authorName": "B",
                "message": "second",
                "refs": "",
            },
        ]
        output = _capture(format_commit_list, data)
        assert "first" in output
        assert "second" in output


class TestFormatCommitDetail:
    """Tests for format_commit_detail."""

    def test_full_commit(self):
        data = {
            "hash": "abcdef1234567890abcdef1234567890abcdef12",
            "authorName": "Alice",
            "authorEmail": "alice@example.com",
            "date": "2025-03-15T12:00:00Z",
            "refs": "HEAD -> main",
            "parents": ["1111222233334444aaaa", "5555666677778888bbbb"],
            "message": "Big refactor",
            "body": "Detailed explanation\nof the change.",
        }
        output = _capture(format_commit_detail, data)
        assert "abcdef1234567890abcdef1234567890abcdef12" in output
        assert "Author: Alice <alice@example.com>" in output
        assert "Date:   2025-03-15T12:00:00Z" in output
        assert "Refs:   HEAD -> main" in output
        assert "11112222" in output  # short parent hash
        assert "55556666" in output
        assert "Big refactor" in output
        assert "Detailed explanation" in output
        assert "of the change." in output

    def test_minimal_commit(self):
        data = {
            "hash": "abc123",
            "authorName": "",
            "authorEmail": "",
            "date": "",
            "refs": "",
            "parents": [],
            "message": "tiny",
            "body": "",
        }
        output = _capture(format_commit_detail, data)
        assert "abc123" in output
        assert "tiny" in output
        # No Author line when both are empty.
        assert "Date:" not in output
        assert "Refs:" not in output
        assert "Parents:" not in output

    def test_body_lines_indented(self):
        data = {
            "hash": "deadbeef",
            "authorName": "X",
            "authorEmail": "",
            "date": "2025-01-01",
            "message": "msg",
            "body": "line1\nline2",
            "refs": "",
            "parents": [],
        }
        output = _capture(format_commit_detail, data)
        for line in output.splitlines():
            if "line1" in line or "line2" in line:
                assert line.startswith("    ")


class TestFormatReposList:
    """Tests for format_repos_list."""

    def test_empty_list(self):
        output = _capture(format_repos_list, [])
        assert "No repositories found." in output

    def test_single_repo(self):
        data = [
            {
                "repoName": "sourcebot",
                "codeHostType": "github",
                "defaultBranch": "main",
                "isFork": False,
                "isArchived": False,
            }
        ]
        output = _capture(format_repos_list, data)
        assert "sourcebot" in output
        assert "github" in output
        assert "main" in output

    def test_fork_and_archived_badges(self):
        data = [
            {
                "repoName": "old-project",
                "codeHostType": "gitlab",
                "defaultBranch": "master",
                "isFork": True,
                "isArchived": True,
            }
        ]
        output = _capture(format_repos_list, data)
        assert "fork" in output
        assert "archived" in output

    def test_no_badges_when_false(self):
        data = [
            {
                "repoName": "fresh",
                "codeHostType": "github",
                "defaultBranch": "main",
                "isFork": False,
                "isArchived": False,
            }
        ]
        output = _capture(format_repos_list, data)
        assert "fork" not in output
        assert "archived" not in output
