"""``sourcebot api`` — raw API passthrough."""

from __future__ import annotations

import json
import sys
from typing import Any

import click

from sourcebot_cli.cli import handle_errors
from sourcebot_cli.output import render_json


@click.command()
@click.argument(
    "method",
    type=click.Choice(
        ["GET", "POST", "PUT", "PATCH", "DELETE"],
        case_sensitive=False,
    ),
)
@click.argument("path")
@click.argument("body", required=False, default=None)
@click.option("-H", "--header", "headers", multiple=True, help="Extra header (Key: Value).")
@click.option("-q", "--query", "queries", multiple=True, help="Query parameter (key=value).")
@handle_errors
@click.pass_context
def api(
    ctx: click.Context,
    method: str,
    path: str,
    body: str | None,
    headers: tuple[str, ...],
    queries: tuple[str, ...],
) -> None:
    """Send a raw API request.

    Examples:

    \b
      sourcebot api GET /api/health
      sourcebot api POST /api/search '{"query": "TODO", "matches": 10}'
      echo '{"query":"auth"}' | sourcebot api POST /api/search -
    """
    client = ctx.obj["get_client"]()

    # Parse body.
    json_body: dict[str, Any] | None = None
    try:
        if body == "-":
            raw = sys.stdin.read()
            json_body = json.loads(raw)
        elif body:
            json_body = json.loads(body)
    except json.JSONDecodeError as exc:
        raise click.BadParameter(
            f"Invalid JSON body: {exc}",
            param_hint="'BODY'",
        ) from exc

    # Parse extra headers.
    extra_headers: dict[str, str] = {}
    for h in headers:
        if ":" not in h:
            raise click.BadParameter(f"Invalid header (missing ':'): {h}", param_hint="'-H'")
        key, _, val = h.partition(":")
        extra_headers[key.strip()] = val.strip()

    # Parse query params.
    params: dict[str, str] = {}
    for q in queries:
        if "=" not in q:
            raise click.BadParameter(f"Invalid query param (missing '='): {q}", param_hint="'-q'")
        key, _, val = q.partition("=")
        params[key.strip()] = val.strip()

    resp = client.request(
        method.upper(),
        path,
        params=params or None,
        json_body=json_body,
        headers=extra_headers or None,
    )

    try:
        data = resp.json()
    except (ValueError, KeyError):
        # Not JSON — print raw text.
        click.echo(resp.text)
        return

    render_json(data)
