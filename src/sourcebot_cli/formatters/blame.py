"""Human-readable formatter for file blame output."""

from __future__ import annotations

from typing import Any

import click


def format_blame(data: dict[str, Any]) -> None:
    """Render blame annotations in a ``git blame``-like format."""
    ranges = data.get("ranges", [])
    commits = data.get("commits", {})

    if not ranges:
        click.echo("No blame data available.")
        return

    # Compute the maximum line number for alignment.
    max_line = 0
    for r in ranges:
        end = r.get("startLine", 0) + r.get("lineCount", 0) - 1
        if end > max_line:
            max_line = end
    line_width = len(str(max_line))

    for r in ranges:
        commit_hash = r.get("hash", "")
        commit = commits.get(commit_hash, {})
        short_hash = commit_hash[:8]
        author = commit.get("authorName", "")[:20]
        date = commit.get("date", "")[:10]
        start = r.get("startLine", 1)
        count = r.get("lineCount", 1)

        for offset in range(count):
            line_num = start + offset
            # Only show commit info on the first line of each range.
            if offset == 0:
                annotation = f"{short_hash} {author:<20} {date}"
            else:
                annotation = " " * (8 + 1 + 20 + 1 + 10)

            click.echo(f"{annotation}  {line_num:>{line_width}}|")
