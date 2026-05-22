"""``sourcebot symbols`` — find symbol definitions and references."""

from __future__ import annotations

from typing import Any

import click

from sourcebot_cli.cli import handle_errors
from sourcebot_cli.output import render


@click.group()
def symbols() -> None:
    """Navigate symbol definitions and references."""


def _symbol_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten symbol results into per-match dicts for ``-f`` templates."""
    items: list[dict[str, Any]] = []
    for f in data.get("files", []):
        for match in f.get("matches", []):
            items.append(
                {
                    "fileName": f.get("fileName", ""),
                    "repository": f.get("repository", ""),
                    "language": f.get("language", ""),
                    "lineContent": match.get("lineContent", ""),
                    "lineNumber": match.get("range", {}).get("start", {}).get("lineNumber", 0),
                    "webUrl": f.get("webUrl", ""),
                }
            )
    return items


def _format_symbol_results(data: dict[str, Any]) -> None:
    """Human-readable formatter for symbol search results."""
    files = data.get("files", [])
    stats = data.get("stats", {})
    total = stats.get("matchCount", 0)

    if not files:
        click.echo("No results found.")
        return

    for f in files:
        repo = f.get("repository", "")
        filename = f.get("fileName", "")
        lang = f.get("language", "")
        header = f"{repo} — {filename}"
        if lang:
            header += f" ({lang})"
        click.echo(click.style(header, bold=True))

        for match in f.get("matches", []):
            line_num = match.get("range", {}).get("start", {}).get("lineNumber", "?")
            content = match.get("lineContent", "").rstrip()
            click.echo(f"  {line_num}| {content}")
        click.echo()

    click.echo(f"-- {total} match{'es' if total != 1 else ''} --")


def _symbol_command(name: str, endpoint: str, summary: str) -> click.Command:
    """Factory for the definitions/references commands (identical structure)."""

    @click.command(name, help=summary)
    @click.argument("symbol_name")
    @click.option("--repo", type=str, default=None, help="Restrict to a repository.")
    @click.option("--lang", type=str, default=None, help="Restrict to a language.")
    @click.option("--rev", type=str, default=None, help="Restrict to a revision.")
    @handle_errors
    @click.pass_context
    def cmd(
        ctx: click.Context,
        symbol_name: str,
        repo: str | None,
        lang: str | None,
        rev: str | None,
    ) -> None:
        client = ctx.obj["get_client"]()

        body: dict[str, Any] = {"symbolName": symbol_name}
        if repo:
            body["repoName"] = repo
        if lang:
            body["language"] = lang
        if rev:
            body["revisionName"] = rev

        resp = client.post(endpoint, json_body=body)
        data = resp.json()

        render(
            data,
            ctx=ctx,
            text_formatter=_format_symbol_results,
            items_fn=_symbol_items,
        )

    return cmd


symbols.add_command(
    _symbol_command(
        "definitions",
        "/api/find_definitions",
        "Find where a symbol is defined.",
    )
)
symbols.add_command(
    _symbol_command(
        "references",
        "/api/find_references",
        "Find all references to a symbol.",
    )
)
