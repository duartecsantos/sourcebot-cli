"""Tests for sourcebot_cli.formatters.blame."""

from __future__ import annotations

import click
from click.testing import CliRunner

from sourcebot_cli.formatters.blame import format_blame


def _capture(fn, *args, **kwargs):
    """Run a formatter inside a Click context and capture stdout."""
    runner = CliRunner()

    @click.command()
    def cmd():
        fn(*args, **kwargs)

    result = runner.invoke(cmd)
    return result.output


class TestFormatBlame:
    """Tests for format_blame."""

    def test_empty_ranges(self):
        output = _capture(format_blame, {"ranges": [], "commits": {}})
        assert "No blame data available." in output

    def test_missing_ranges_key(self):
        output = _capture(format_blame, {"commits": {}})
        assert "No blame data available." in output

    def test_single_range_single_line(self):
        data = {
            "ranges": [{"hash": "abcdef1234567890", "startLine": 1, "lineCount": 1}],
            "commits": {
                "abcdef1234567890": {
                    "authorName": "Alice",
                    "date": "2025-01-15T10:00:00Z",
                    "message": "initial",
                }
            },
        }
        output = _capture(format_blame, data)
        assert "abcdef12" in output
        assert "Alice" in output
        assert "2025-01-15" in output
        assert "1|" in output

    def test_multi_line_range_annotation_only_on_first(self):
        data = {
            "ranges": [{"hash": "abc12345ffffffff", "startLine": 5, "lineCount": 3}],
            "commits": {
                "abc12345ffffffff": {
                    "authorName": "Bob",
                    "date": "2024-06-01T00:00:00Z",
                    "message": "fix",
                }
            },
        }
        output = _capture(format_blame, data)
        lines = output.strip().splitlines()
        assert len(lines) == 3
        # First line has the annotation.
        assert "abc12345" in lines[0]
        assert "Bob" in lines[0]
        # Subsequent lines should NOT have the hash.
        assert "abc12345" not in lines[1]
        assert "abc12345" not in lines[2]
        # But all lines have their line numbers.
        assert "5|" in lines[0]
        assert "6|" in lines[1]
        assert "7|" in lines[2]

    def test_multiple_ranges(self):
        data = {
            "ranges": [
                {"hash": "aaaa0000bbbb1111", "startLine": 1, "lineCount": 2},
                {"hash": "cccc2222dddd3333", "startLine": 3, "lineCount": 1},
            ],
            "commits": {
                "aaaa0000bbbb1111": {
                    "authorName": "Alice",
                    "date": "2025-01-01",
                    "message": "a",
                },
                "cccc2222dddd3333": {
                    "authorName": "Charlie",
                    "date": "2025-02-02",
                    "message": "b",
                },
            },
        }
        output = _capture(format_blame, data)
        assert "aaaa0000" in output
        assert "cccc2222" in output
        assert "Alice" in output
        assert "Charlie" in output

    def test_author_name_truncated_to_20_chars(self):
        long_name = "A" * 30
        data = {
            "ranges": [{"hash": "abcdef1234567890", "startLine": 1, "lineCount": 1}],
            "commits": {
                "abcdef1234567890": {
                    "authorName": long_name,
                    "date": "2025-01-01",
                    "message": "x",
                }
            },
        }
        output = _capture(format_blame, data)
        # The author name should be at most 20 characters.
        assert "A" * 20 in output
        assert "A" * 21 not in output

    def test_line_number_alignment(self):
        data = {
            "ranges": [
                {"hash": "abcdef1234567890", "startLine": 99, "lineCount": 2},
            ],
            "commits": {
                "abcdef1234567890": {
                    "authorName": "X",
                    "date": "2025-01-01",
                    "message": "m",
                }
            },
        }
        output = _capture(format_blame, data)
        assert " 99|" in output
        assert "100|" in output
