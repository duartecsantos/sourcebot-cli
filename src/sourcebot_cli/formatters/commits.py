"""Human-readable formatters for commit and repository list output."""

from __future__ import annotations

from typing import Any

import click


def format_commit_list(data: list[dict[str, Any]]) -> None:
    """Render a list of commits in compact log format."""
    if not data:
        click.echo("No commits found.")
        return

    for c in data:
        short_hash = c.get("hash", "")[:8]
        date = c.get("date", "")[:10]
        author = c.get("authorName", "")
        message = c.get("message", "").strip()
        refs = c.get("refs", "")

        line = click.style(short_hash, fg="yellow") + " "
        line += click.style(date, dim=True) + " "
        line += f"{author}: {message}"
        if refs:
            line += click.style(f" ({refs})", fg="cyan")
        click.echo(line)


def format_commit_detail(data: dict[str, Any]) -> None:
    """Render full details for a single commit."""
    click.echo(f"commit {click.style(data.get('hash', ''), fg='yellow')}")

    author = data.get("authorName", "")
    email = data.get("authorEmail", "")
    if author or email:
        click.echo(f"Author: {author} <{email}>")

    date = data.get("date", "")
    if date:
        click.echo(f"Date:   {date}")

    refs = data.get("refs", "")
    if refs:
        click.echo(f"Refs:   {refs}")

    parents = data.get("parents", [])
    if parents:
        click.echo(f"Parents: {', '.join(p[:8] for p in parents)}")

    click.echo()
    message = data.get("message", "").strip()
    body = data.get("body", "").strip()
    click.echo(f"    {message}")
    if body:
        for line in body.splitlines():
            click.echo(f"    {line}")
    click.echo()


def format_repos_list(data: list[dict[str, Any]]) -> None:
    """Render a list of repositories as a compact table."""
    if not data:
        click.echo("No repositories found.")
        return

    # Compute column widths.
    name_width = max(len(r.get("repoName", "")) for r in data)
    name_width = min(name_width, 60)

    for r in data:
        name = r.get("repoName", "")[:60]
        host = r.get("codeHostType", "")
        branch = r.get("defaultBranch", "")

        badges: list[str] = []
        if r.get("isFork"):
            badges.append("fork")
        if r.get("isArchived"):
            badges.append("archived")

        line = f"  {name:<{name_width}}  {host:<16}  {branch}"
        if badges:
            line += "  " + click.style(f"[{', '.join(badges)}]", dim=True)
        click.echo(line)
