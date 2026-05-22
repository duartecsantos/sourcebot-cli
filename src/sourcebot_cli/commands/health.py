"""``sourcebot health`` — check server health."""

from __future__ import annotations

import click

from sourcebot_cli.cli import handle_errors
from sourcebot_cli.errors import EXIT_GENERAL_ERROR


@click.command()
@handle_errors
@click.pass_context
def health(ctx: click.Context) -> None:
    """Check whether the SourceBot server is healthy (exit 0 if ok)."""
    client = ctx.obj["get_client"]()
    resp = client.get("/api/health")
    data = resp.json()

    if ctx.obj.get("json"):
        from sourcebot_cli.output import render_json

        render_json(data)
        return

    status = data.get("status", "unknown")
    if status == "ok":
        click.echo("ok")
    else:
        click.echo(f"unhealthy: {status}", err=True)
        ctx.exit(EXIT_GENERAL_ERROR)
