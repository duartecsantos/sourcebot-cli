"""``sourcebot file`` — read files, browse trees, and view blame."""

from __future__ import annotations

from typing import Any

import click

from sourcebot_cli.cli import handle_errors
from sourcebot_cli.output import render


@click.group()
def file() -> None:
    """Read files, browse directory trees, and view blame."""


@file.command("read")
@click.argument("repo")
@click.argument("path")
@click.option("--ref", type=str, default=None, help="Git ref (branch, tag, or SHA).")
@click.option("--no-line-numbers", is_flag=True, default=False, help="Hide line numbers.")
@click.option(
    "--range",
    "line_range",
    type=str,
    default=None,
    help="Line range to display, e.g. '10:50'.",
)
@handle_errors
@click.pass_context
def file_read(
    ctx: click.Context,
    repo: str,
    path: str,
    ref: str | None,
    no_line_numbers: bool,
    line_range: str | None,
) -> None:
    """Read a file's contents.

    \b
    Examples:
      sourcebot file read my-org/repo src/main.ts
      sourcebot file read my-org/repo src/main.ts --ref feature/branch
      sourcebot file read my-org/repo src/main.ts --range 10:50
    """
    client = ctx.obj["get_client"]()

    params: dict[str, Any] = {"repo": repo, "path": path}
    if ref:
        params["ref"] = ref

    resp = client.get("/api/source", params=params)
    data = resp.json()

    def text_formatter(d: dict[str, Any]) -> None:
        source = d.get("source", "")
        lines = source.splitlines()

        # Apply line range filter.
        start, end = 1, len(lines)
        if line_range:
            parts = line_range.split(":")
            if len(parts) != 2:
                raise click.BadParameter(
                    f"Invalid range '{line_range}', expected START:END",
                    param_hint="'--range'",
                )
            try:
                start = int(parts[0]) if parts[0] else 1
                end = int(parts[1]) if parts[1] else len(lines)
            except ValueError as exc:
                raise click.BadParameter(
                    f"Invalid range '{line_range}', expected integers",
                    param_hint="'--range'",
                ) from exc
            if start < 1 or end < 1:
                raise click.BadParameter(
                    f"Range values must be positive integers, got '{line_range}'",
                    param_hint="'--range'",
                )
            if start > end:
                raise click.BadParameter(
                    f"Start must be <= end, got '{line_range}'",
                    param_hint="'--range'",
                )
            start = max(1, start)
            end = min(len(lines), end)

        width = len(str(end))
        for i in range(start - 1, end):
            line = lines[i] if i < len(lines) else ""
            if not no_line_numbers:
                click.echo(f"{i + 1:>{width}}| {line}")
            else:
                click.echo(line)

    def items_fn(d: dict[str, Any]) -> list[dict[str, Any]]:
        return [
            {
                "source": d.get("source", ""),
                "language": d.get("language", ""),
                "path": d.get("path", ""),
                "repo": d.get("repo", ""),
                "webUrl": d.get("webUrl", ""),
            }
        ]

    render(data, ctx=ctx, text_formatter=text_formatter, items_fn=items_fn)


@file.command("tree")
@click.argument("repo")
@click.argument("path", default="")
@click.option("--ref", type=str, default=None, help="Git ref (branch, tag, or SHA).")
@click.option(
    "--depth",
    type=click.IntRange(min=0),
    default=1,
    show_default=True,
    help="Recursion depth (0 for full tree).",
)
@handle_errors
@click.pass_context
def file_tree(
    ctx: click.Context,
    repo: str,
    path: str,
    ref: str | None,
    depth: int,
) -> None:
    """List a directory tree.

    \b
    Examples:
      sourcebot file tree my-org/repo
      sourcebot file tree my-org/repo src/ --depth 3
    """
    client = ctx.obj["get_client"]()

    body: dict[str, Any] = {
        "repoName": repo,
        "revisionName": ref or "HEAD",
        "paths": [path] if path else [""],
    }

    resp = client.post("/api/tree", json_body=body)
    data = resp.json()

    from sourcebot_cli.formatters.tree import format_tree

    def text_formatter(d: dict[str, Any]) -> None:
        tree = d.get("tree")
        if tree:
            format_tree(tree, max_depth=depth)

    render(data, ctx=ctx, text_formatter=text_formatter)


@file.command("blame")
@click.argument("repo")
@click.argument("path")
@click.option("--ref", type=str, default=None, help="Git ref (branch, tag, or SHA).")
@handle_errors
@click.pass_context
def file_blame(
    ctx: click.Context,
    repo: str,
    path: str,
    ref: str | None,
) -> None:
    """Show file blame annotations.

    \b
    Examples:
      sourcebot file blame my-org/repo src/main.ts
      sourcebot file blame my-org/repo src/main.ts --ref v2.0
    """
    client = ctx.obj["get_client"]()

    params: dict[str, Any] = {"repo": repo, "path": path}
    if ref:
        params["ref"] = ref

    resp = client.get("/api/blame", params=params)
    data = resp.json()

    from sourcebot_cli.formatters.blame import format_blame

    def items_fn(d: dict[str, Any]) -> list[dict[str, Any]]:
        return _blame_items(d)

    render(data, ctx=ctx, text_formatter=format_blame, items_fn=items_fn)


def _blame_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten blame data into per-line dicts for ``-f`` templates."""
    ranges = data.get("ranges", [])
    commits = data.get("commits", {})
    items: list[dict[str, Any]] = []

    for r in ranges:
        commit_hash = r.get("hash", "")
        commit = commits.get(commit_hash, {})
        start = r.get("startLine", 1)
        count = r.get("lineCount", 1)
        for offset in range(count):
            items.append(
                {
                    "line": start + offset,
                    "hash": commit_hash[:8],
                    "author": commit.get("authorName", ""),
                    "date": commit.get("date", "")[:10],
                    "message": commit.get("message", ""),
                }
            )

    return items
