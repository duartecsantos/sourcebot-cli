"""Tests for sourcebot_cli.formatters.tree."""

from __future__ import annotations

import click
from click.testing import CliRunner

from sourcebot_cli.formatters.tree import format_tree


def _capture(fn, *args, **kwargs):
    """Run a formatter inside a Click context and capture stdout."""
    runner = CliRunner()

    @click.command()
    def cmd():
        fn(*args, **kwargs)

    result = runner.invoke(cmd)
    return result.output


class TestFormatTree:
    """Tests for format_tree."""

    def test_root_only_no_children(self):
        output = _capture(format_tree, {"name": "myrepo", "children": []})
        lines = output.strip().splitlines()
        assert len(lines) == 1
        assert "myrepo" in lines[0]

    def test_empty_name_shows_dot(self):
        output = _capture(format_tree, {"name": "", "children": []})
        assert "." in output

    def test_files_listed(self):
        node = {
            "name": "root",
            "children": [
                {"name": "README.md", "type": "blob"},
                {"name": "setup.py", "type": "blob"},
            ],
        }
        output = _capture(format_tree, node)
        assert "README.md" in output
        assert "setup.py" in output

    def test_directories_sorted_first(self):
        node = {
            "name": "root",
            "children": [
                {"name": "zebra.txt", "type": "blob"},
                {"name": "alpha_dir", "type": "tree", "children": []},
                {"name": "apple.txt", "type": "blob"},
            ],
        }
        output = _capture(format_tree, node)
        lines = [line for line in output.strip().splitlines() if line.strip()]
        # First child (line index 1) should be the directory.
        assert "alpha_dir" in lines[1]

    def test_box_drawing_characters(self):
        node = {
            "name": "root",
            "children": [
                {"name": "a.txt", "type": "blob"},
                {"name": "b.txt", "type": "blob"},
            ],
        }
        output = _capture(format_tree, node)
        assert "├──" in output  # TEE
        assert "└──" in output  # CORNER

    def test_directory_has_trailing_slash(self):
        node = {
            "name": "root",
            "children": [
                {"name": "src", "type": "tree", "children": []},
            ],
        }
        output = _capture(format_tree, node)
        assert "src/" in output

    def test_max_depth_limits_rendering(self):
        node = {
            "name": "root",
            "children": [
                {
                    "name": "level1",
                    "type": "tree",
                    "children": [
                        {
                            "name": "level2",
                            "type": "tree",
                            "children": [
                                {"name": "deep.txt", "type": "blob"},
                            ],
                        }
                    ],
                }
            ],
        }
        output = _capture(format_tree, node, max_depth=1)
        assert "level1" in output
        # level2 is at depth 2, so it should NOT appear with max_depth=1.
        assert "level2" not in output
        assert "deep.txt" not in output

    def test_max_depth_zero_unlimited(self):
        node = {
            "name": "root",
            "children": [
                {
                    "name": "d1",
                    "type": "tree",
                    "children": [
                        {
                            "name": "d2",
                            "type": "tree",
                            "children": [
                                {"name": "leaf.txt", "type": "blob"},
                            ],
                        }
                    ],
                }
            ],
        }
        output = _capture(format_tree, node, max_depth=0)
        assert "d1" in output
        assert "d2" in output
        assert "leaf.txt" in output
