"""``sourcebot version`` — show connected server version."""

from __future__ import annotations

import click

from sourcebot_cli.cli import handle_errors


@click.command()
@handle_errors
@click.pass_context
def version(ctx: click.Context) -> None:
    """Show the connected SourceBot server version."""
    client = ctx.obj["get_client"]()
    resp = client.get("/api/version")
    data = resp.json()

    if ctx.obj.get("json"):
        from sourcebot_cli.output import render_json

        render_json(data)
        return

    endpoint = ctx.obj["config"].endpoint
    click.echo(f"server: {data.get('version', 'unknown')} ({endpoint})")
