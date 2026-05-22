"""Tests for sourcebot_cli.formatters.diff."""

from __future__ import annotations

import click
from click.testing import CliRunner

from sourcebot_cli.formatters.diff import format_diff


def _capture(fn, *args, **kwargs):
    """Run a formatter inside a Click context and capture stdout."""
    runner = CliRunner()

    @click.command()
    def cmd():
        fn(*args, **kwargs)

    result = runner.invoke(cmd)
    return result.output


class TestFormatDiff:
    """Tests for format_diff."""

    def test_empty_files(self):
        output = _capture(format_diff, {"files": []})
        assert "No changes." in output

    def test_missing_files_key(self):
        output = _capture(format_diff, {})
        assert "No changes." in output

    def test_modified_file(self):
        data = {
            "files": [
                {
                    "oldPath": "a.py",
                    "newPath": "a.py",
                    "hunks": [
                        {
                            "oldRange": {"start": 1, "lines": 3},
                            "newRange": {"start": 1, "lines": 4},
                            "heading": "def foo",
                            "body": " line1\n-old\n+new\n+added\n line3",
                        }
                    ],
                }
            ]
        }
        output = _capture(format_diff, data)
        assert "--- a.py" in output
        assert "+++ a.py" in output
        assert "@@ -1,3 +1,4 @@ def foo" in output
        assert "line1" in output

    def test_added_file(self):
        data = {
            "files": [
                {
                    "oldPath": None,
                    "newPath": "new_file.py",
                    "hunks": [
                        {
                            "oldRange": {"start": 0, "lines": 0},
                            "newRange": {"start": 1, "lines": 2},
                            "heading": "",
                            "body": "+line1\n+line2",
                        }
                    ],
                }
            ]
        }
        output = _capture(format_diff, data)
        assert "--- /dev/null" in output
        assert "+++ new_file.py" in output

    def test_deleted_file(self):
        data = {
            "files": [
                {
                    "oldPath": "removed.py",
                    "newPath": None,
                    "hunks": [
                        {
                            "oldRange": {"start": 1, "lines": 1},
                            "newRange": {"start": 0, "lines": 0},
                            "heading": "",
                            "body": "-gone",
                        }
                    ],
                }
            ]
        }
        output = _capture(format_diff, data)
        assert "--- removed.py" in output
        assert "+++ /dev/null" in output

    def test_renamed_file(self):
        data = {
            "files": [
                {
                    "oldPath": "old_name.py",
                    "newPath": "new_name.py",
                    "hunks": [],
                }
            ]
        }
        output = _capture(format_diff, data)
        assert "--- old_name.py" in output
        assert "+++ new_name.py" in output

    def test_hunk_without_heading(self):
        data = {
            "files": [
                {
                    "oldPath": "f.py",
                    "newPath": "f.py",
                    "hunks": [
                        {
                            "oldRange": {"start": 10, "lines": 2},
                            "newRange": {"start": 10, "lines": 2},
                            "heading": "",
                            "body": " ctx\n-old\n+new",
                        }
                    ],
                }
            ]
        }
        output = _capture(format_diff, data)
        assert "@@ -10,2 +10,2 @@" in output
        # No trailing heading text.
        for line in output.splitlines():
            if line.startswith("@@"):
                assert line.rstrip().endswith("@@")

    def test_multiple_hunks(self):
        data = {
            "files": [
                {
                    "oldPath": "f.py",
                    "newPath": "f.py",
                    "hunks": [
                        {
                            "oldRange": {"start": 1, "lines": 1},
                            "newRange": {"start": 1, "lines": 1},
                            "heading": "",
                            "body": "-a\n+b",
                        },
                        {
                            "oldRange": {"start": 50, "lines": 1},
                            "newRange": {"start": 50, "lines": 1},
                            "heading": "class Bar",
                            "body": "-x\n+y",
                        },
                    ],
                }
            ]
        }
        output = _capture(format_diff, data)
        assert "@@ -1,1 +1,1 @@" in output
        assert "@@ -50,1 +50,1 @@ class Bar" in output
