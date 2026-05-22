"""``sourcebot commits`` — git history: list, show, diff, and authors."""

from __future__ import annotations

from typing import Any

import click

from sourcebot_cli.cli import handle_errors
from sourcebot_cli.output import render
from sourcebot_cli.pagination import auto_paginate, parse_link_header


@click.group()
def commits() -> None:
    """Browse git commit history."""


@commits.command("list")
@click.argument("repo")
@click.option("-q", "--query", type=str, default=None, help="Filter by commit message (regex).")
@click.option("--author", type=str, default=None, help="Filter by author name/email.")
@click.option("--since", type=str, default=None, help="Commits after date (ISO 8601 or relative).")
@click.option("--until", type=str, default=None, help="Commits before date.")
@click.option("--ref", type=str, default=None, help="Git ref to list from (default HEAD).")
@click.option("--path", type=str, default=None, help="Restrict to commits touching this path.")
@click.option("--page", type=click.IntRange(min=1), default=1, help="Page number.")
@click.option(
    "--per-page",
    type=click.IntRange(min=1, max=100),
    default=50,
    show_default=True,
    help="Results per page (max 100).",
)
@click.option("--all", "fetch_all", is_flag=True, default=False, help="Fetch all pages.")
@handle_errors
@click.pass_context
def commits_list(
    ctx: click.Context,
    repo: str,
    query: str | None,
    author: str | None,
    since: str | None,
    until: str | None,
    ref: str | None,
    path: str | None,
    page: int,
    per_page: int,
    fetch_all: bool,
) -> None:
    """List commits for a repository.

    \b
    Examples:
      sourcebot commits list my-org/repo
      sourcebot commits list my-org/repo --author "alice" --since "30 days ago"
      sourcebot commits list my-org/repo --path src/main.ts
    """
    client = ctx.obj["get_client"]()

    def build_params(p: int) -> dict[str, Any]:
        params: dict[str, Any] = {"repo": repo, "page": p, "perPage": per_page}
        if query:
            params["query"] = query
        if author:
            params["author"] = author
        if since:
            params["since"] = since
        if until:
            params["until"] = until
        if ref:
            params["ref"] = ref
        if path:
            params["path"] = path
        return params

    def fetch_page(p: int) -> tuple[list[Any], dict[str, str]]:
        resp = client.get("/api/commits", params=build_params(p))
        links = parse_link_header(resp.headers.get("link"))
        return resp.json(), links

    if fetch_all:
        data = auto_paginate(fetch_page, start_page=page)
    else:
        data, _ = fetch_page(page)

    from sourcebot_cli.formatters.commits import format_commit_list

    render(data, ctx=ctx, text_formatter=format_commit_list)


@commits.command("show")
@click.argument("repo")
@click.argument("ref")
@handle_errors
@click.pass_context
def commits_show(ctx: click.Context, repo: str, ref: str) -> None:
    """Show details for a single commit.

    \b
    Examples:
      sourcebot commits show my-org/repo abc1234
      sourcebot commits show my-org/repo HEAD
    """
    client = ctx.obj["get_client"]()
    resp = client.get("/api/commit", params={"repo": repo, "ref": ref})
    data = resp.json()

    from sourcebot_cli.formatters.commits import format_commit_detail

    render(data, ctx=ctx, text_formatter=format_commit_detail)


@commits.command("diff")
@click.argument("repo")
@click.argument("base")
@click.argument("head")
@click.option("--path", type=str, default=None, help="Restrict diff to a single file path.")
@handle_errors
@click.pass_context
def commits_diff(
    ctx: click.Context,
    repo: str,
    base: str,
    head: str,
    path: str | None,
) -> None:
    """Show diff between two refs.

    \b
    Examples:
      sourcebot commits diff my-org/repo main feature/branch
      sourcebot commits diff my-org/repo abc1234 def5678 --path src/main.ts
    """
    client = ctx.obj["get_client"]()

    params: dict[str, Any] = {"repo": repo, "base": base, "head": head}
    if path:
        params["path"] = path

    resp = client.get("/api/diff", params=params)
    data = resp.json()

    from sourcebot_cli.formatters.diff import format_diff

    render(data, ctx=ctx, text_formatter=format_diff)


@commits.command("authors")
@click.argument("repo")
@click.option("--ref", type=str, default=None, help="Git ref (default HEAD).")
@click.option("--path", type=str, default=None, help="Restrict to authors who touched this path.")
@click.option("--page", type=click.IntRange(min=1), default=1, help="Page number.")
@click.option(
    "--per-page",
    type=click.IntRange(min=1, max=100),
    default=50,
    show_default=True,
    help="Results per page (max 100).",
)
@handle_errors
@click.pass_context
def commits_authors(
    ctx: click.Context,
    repo: str,
    ref: str | None,
    path: str | None,
    page: int,
    per_page: int,
) -> None:
    """List commit authors ranked by commit count.

    \b
    Examples:
      sourcebot commits authors my-org/repo
      sourcebot commits authors my-org/repo --path src/
    """
    client = ctx.obj["get_client"]()

    params: dict[str, Any] = {"repo": repo, "page": page, "perPage": per_page}
    if ref:
        params["ref"] = ref
    if path:
        params["path"] = path

    resp = client.get("/api/commits/authors", params=params)
    data = resp.json()

    def text_formatter(items: list[dict[str, Any]]) -> None:
        if not items:
            click.echo("No authors found.")
            return
        for item in items:
            name = item.get("name", "")
            email = item.get("email", "")
            count = item.get("commitCount", 0)
            click.echo(f"  {count:>5}  {name} <{email}>")

    render(data, ctx=ctx, text_formatter=text_formatter)
