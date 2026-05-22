"""Tests for sourcebot_cli.formatters.search."""

from __future__ import annotations

import click
from click.testing import CliRunner

from sourcebot_cli.formatters.search import (
    format_search_chunk,
    format_search_footer,
    format_search_results,
)


def _capture(fn, *args, **kwargs):
    """Run a formatter inside a Click context and capture stdout."""
    runner = CliRunner()

    @click.command()
    def cmd():
        fn(*args, **kwargs)

    result = runner.invoke(cmd)
    return result.output


class TestFormatSearchResults:
    """Tests for format_search_results."""

    def test_no_results(self):
        output = _capture(format_search_results, {"files": [], "stats": {}})
        assert "No results found." in output

    def test_single_file_single_chunk(self):
        data = {
            "files": [
                {
                    "fileName": {"text": "main.py"},
                    "repository": "myrepo",
                    "language": "Python",
                    "chunks": [
                        {
                            "content": "import os\nprint('hello')\n",
                            "contentStart": {"lineNumber": 1},
                            "matchRanges": [
                                {"start": {"lineNumber": 2}, "end": {"lineNumber": 2}}
                            ],
                        }
                    ],
                }
            ],
            "stats": {"fileCount": 1, "actualMatchCount": 1, "duration": 42},
            "isSearchExhaustive": True,
        }
        output = _capture(format_search_results, data)
        assert "myrepo" in output
        assert "main.py" in output
        assert "(Python)" in output
        assert "1 file" in output
        assert "1 match" in output
        assert "42ms" in output

    def test_multiple_files(self):
        files = [
            {
                "fileName": {"text": f"file{i}.py"},
                "repository": "repo",
                "language": "",
                "chunks": [],
            }
            for i in range(3)
        ]
        data = {
            "files": files,
            "stats": {"fileCount": 3, "actualMatchCount": 5},
            "isSearchExhaustive": True,
        }
        output = _capture(format_search_results, data)
        assert "file0.py" in output
        assert "file1.py" in output
        assert "file2.py" in output
        assert "3 files" in output
        assert "5 matches" in output

    def test_non_exhaustive_shows_truncated(self):
        data = {
            "files": [
                {
                    "fileName": {"text": "a.py"},
                    "repository": "r",
                    "language": "",
                    "chunks": [],
                }
            ],
            "stats": {"fileCount": 1, "actualMatchCount": 1},
            "isSearchExhaustive": False,
        }
        output = _capture(format_search_results, data)
        assert "results truncated" in output

    def test_line_numbers_displayed(self):
        data = {
            "files": [
                {
                    "fileName": {"text": "test.py"},
                    "repository": "r",
                    "language": "",
                    "chunks": [
                        {
                            "content": "line one\nline two\nline three",
                            "contentStart": {"lineNumber": 10},
                            "matchRanges": [],
                        }
                    ],
                }
            ],
            "stats": {},
            "isSearchExhaustive": True,
        }
        output = _capture(format_search_results, data)
        assert "10|" in output
        assert "11|" in output
        assert "12|" in output


class TestFormatSearchChunk:
    """Tests for format_search_chunk."""

    def test_renders_file_headers(self):
        files = [
            {
                "fileName": {"text": "chunk.py"},
                "repository": "myrepo",
                "language": "Python",
                "chunks": [],
            }
        ]
        output = _capture(format_search_chunk, files)
        assert "myrepo" in output
        assert "chunk.py" in output

    def test_empty_chunk_list(self):
        output = _capture(format_search_chunk, [])
        assert output.strip() == ""


class TestFormatSearchFooter:
    """Tests for format_search_footer."""

    def test_basic_footer(self):
        stats = {"fileCount": 5, "actualMatchCount": 12, "duration": 100}
        output = _capture(format_search_footer, stats, True)
        assert "5 files" in output
        assert "12 matches" in output
        assert "100ms" in output

    def test_singular_forms(self):
        stats = {"fileCount": 1, "actualMatchCount": 1}
        output = _capture(format_search_footer, stats, True)
        assert "1 file," in output
        assert "1 match " in output or "1 match --" in output

    def test_not_exhaustive_footer(self):
        stats = {"fileCount": 2, "actualMatchCount": 3}
        output = _capture(format_search_footer, stats, False)
        assert "results truncated" in output

    def test_no_duration_omitted(self):
        stats = {"fileCount": 1, "actualMatchCount": 1, "duration": 0}
        output = _capture(format_search_footer, stats, True)
        assert "ms" not in output
