"""Human-readable formatter for code search results."""

from __future__ import annotations

from typing import Any

import click


def format_search_results(data: dict[str, Any]) -> None:
    """Render a full (blocking) search response to the terminal."""
    files = data.get("files", [])
    stats = data.get("stats", {})
    is_exhaustive = data.get("isSearchExhaustive", True)

    if not files:
        click.echo("No results found.")
        return

    for f in files:
        _render_file(f)

    _render_footer(stats, is_exhaustive)


def format_search_chunk(files: list[dict[str, Any]]) -> None:
    """Render a single streaming chunk (list of files) to the terminal."""
    for f in files:
        _render_file(f)


def format_search_footer(stats: dict[str, Any], is_exhaustive: bool) -> None:
    """Render the search summary footer."""
    _render_footer(stats, is_exhaustive)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _render_file(f: dict[str, Any]) -> None:
    """Render one file's matches in ripgrep-style output."""
    filename = f.get("fileName", {}).get("text", "")
    repo = f.get("repository", "")
    lang = f.get("language", "")

    header = f"{repo} — {filename}"
    if lang:
        header += f" ({lang})"
    click.echo(click.style(header, bold=True))

    for chunk in f.get("chunks", []):
        content = chunk.get("content", "")
        start_line = chunk.get("contentStart", {}).get("lineNumber", 1)
        match_ranges = chunk.get("matchRanges", [])

        lines = content.splitlines()
        width = len(str(start_line + len(lines)))

        # Build a set of line numbers that contain a match for highlighting.
        match_lines: set[int] = set()
        for mr in match_ranges:
            s = mr.get("start", {}).get("lineNumber", 0)
            e = mr.get("end", {}).get("lineNumber", s)
            for ln in range(s, e + 1):
                match_lines.add(ln)

        for i, line in enumerate(lines):
            line_num = start_line + i
            prefix = f"  {line_num:>{width}}| "
            if line_num in match_lines:
                click.echo(click.style(prefix, dim=True) + click.style(line, fg="yellow"))
            else:
                click.echo(click.style(prefix, dim=True) + line)

    click.echo()


def _render_footer(stats: dict[str, Any], is_exhaustive: bool) -> None:
    """Render the summary line at the bottom of search output."""
    file_count = stats.get("fileCount", 0)
    match_count = stats.get("actualMatchCount", 0)
    duration_ms = stats.get("duration", 0)

    parts = [
        f"{file_count} file{'s' if file_count != 1 else ''}",
        f"{match_count} match{'es' if match_count != 1 else ''}",
    ]
    if duration_ms:
        parts.append(f"{duration_ms:.0f}ms")
    if not is_exhaustive:
        parts.append("results truncated")

    click.echo(click.style(f"-- {', '.join(parts)} --", dim=True))
