"""``sourcebot repos`` — repository listing and details."""

from __future__ import annotations

from typing import Any

import click

from sourcebot_cli.cli import handle_errors
from sourcebot_cli.errors import EXIT_NOT_FOUND
from sourcebot_cli.output import render
from sourcebot_cli.pagination import auto_paginate, parse_link_header


@click.group()
def repos() -> None:
    """List and inspect indexed repositories."""


@repos.command("list")
@click.option("-q", "--query", type=str, default=None, help="Filter repos by name.")
@click.option(
    "--sort",
    type=click.Choice(["name", "pushed"]),
    default="name",
    show_default=True,
    help="Sort field.",
)
@click.option(
    "--direction",
    type=click.Choice(["asc", "desc"]),
    default="asc",
    show_default=True,
    help="Sort direction.",
)
@click.option("--page", type=click.IntRange(min=1), default=1, help="Page number.")
@click.option(
    "--per-page",
    type=click.IntRange(min=1, max=100),
    default=30,
    show_default=True,
    help="Results per page (max 100).",
)
@click.option("--all", "fetch_all", is_flag=True, default=False, help="Fetch all pages.")
@handle_errors
@click.pass_context
def repos_list(
    ctx: click.Context,
    query: str | None,
    sort: str,
    direction: str,
    page: int,
    per_page: int,
    fetch_all: bool,
) -> None:
    """List indexed repositories."""
    client = ctx.obj["get_client"]()

    def fetch_page(p: int) -> tuple[list[Any], dict[str, str]]:
        params: dict[str, Any] = {
            "page": p,
            "perPage": per_page,
            "sort": sort,
            "direction": direction,
        }
        if query:
            params["query"] = query
        resp = client.get("/api/repos", params=params)
        links = parse_link_header(resp.headers.get("link"))
        return resp.json(), links

    if fetch_all:
        data = auto_paginate(fetch_page, start_page=page)
    else:
        data, _ = fetch_page(page)

    from sourcebot_cli.formatters.commits import format_repos_list

    render(data, ctx=ctx, text_formatter=format_repos_list)


@repos.command("show")
@click.argument("repo_name")
@handle_errors
@click.pass_context
def repos_show(ctx: click.Context, repo_name: str) -> None:
    """Show details for a single repository."""
    client = ctx.obj["get_client"]()
    resp = client.get("/api/repos", params={"query": repo_name, "perPage": 100})
    items = resp.json()

    # Find an exact match.
    match = None
    for item in items:
        if item.get("repoName") == repo_name:
            match = item
            break

    if match is None:
        click.echo(f"Repository not found: {repo_name}", err=True)
        ctx.exit(EXIT_NOT_FOUND)
        return

    if ctx.obj.get("json"):
        from sourcebot_cli.output import render_json

        render_json(match)
        return

    click.echo(f"Name:          {match.get('repoName', '')}")
    if match.get("repoDisplayName"):
        click.echo(f"Display name:  {match['repoDisplayName']}")
    click.echo(f"Code host:     {match.get('codeHostType', '')}")
    click.echo(f"Default branch:{match.get('defaultBranch', '')}")
    click.echo(f"Fork:          {match.get('isFork', False)}")
    click.echo(f"Archived:      {match.get('isArchived', False)}")
    if match.get("indexedAt"):
        click.echo(f"Indexed at:    {match['indexedAt']}")
    if match.get("pushedAt"):
        click.echo(f"Pushed at:     {match['pushedAt']}")
    if match.get("webUrl"):
        click.echo(f"Web URL:       {match['webUrl']}")
    if match.get("externalWebUrl"):
        click.echo(f"External URL:  {match['externalWebUrl']}")
