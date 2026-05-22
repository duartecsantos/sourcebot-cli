"""``sourcebot config`` — manage CLI configuration."""

from __future__ import annotations

import sys

import click

from sourcebot_cli.config import config_path, load_config, save_config
from sourcebot_cli.errors import EXIT_USAGE_ERROR


@click.group()
def config() -> None:
    """Manage CLI configuration (endpoint, token)."""


@config.command("set")
@click.option("--endpoint", type=str, default=None, help="SourceBot instance URL.")
@click.option("--token", type=str, default=None, help="API key (use '-' for stdin).")
@click.option(
    "--ca-bundle",
    type=str,
    default=None,
    help="Path to a CA certificate bundle (.pem) for SSL verification.",
)
@click.pass_context
def config_set(
    ctx: click.Context,
    endpoint: str | None,
    token: str | None,
    ca_bundle: str | None,
) -> None:
    """Set configuration values."""
    if endpoint is None and token is None and ca_bundle is None:
        click.echo("Nothing to set. Use --endpoint, --token, and/or --ca-bundle.", err=True)
        ctx.exit(EXIT_USAGE_ERROR)
        return

    # Read token from stdin when '-' is given.
    if token == "-":  # noqa: S105
        token = sys.stdin.readline().strip()
        if not token:
            click.echo("Error: no token provided on stdin.", err=True)
            ctx.exit(EXIT_USAGE_ERROR)
            return

    path = save_config(endpoint=endpoint, token=token, ca_bundle=ca_bundle)
    click.echo(f"Config saved to {path}")

    # Verify connectivity if endpoint was set or is already configured.
    cfg = load_config()
    if cfg.endpoint and cfg.token:
        from sourcebot_cli.client import SourceBotClient

        client: SourceBotClient | None = None
        try:
            client = SourceBotClient(cfg, timeout=10)
            health_resp = client.get("/api/health")
            health_data = health_resp.json()
            if health_data.get("status") == "ok":
                version_resp = client.get("/api/version")
                ver = version_resp.json().get("version", "unknown")
                click.echo(f"Connected to {cfg.endpoint} (server {ver})")
            else:
                status = health_data.get("status")
                click.echo(f"Warning: server returned status '{status}'", err=True)
        except Exception as exc:
            click.echo(f"Warning: could not verify connection: {exc}", err=True)
        finally:
            if client is not None:
                client.close()


@config.command("get")
@click.pass_context
def config_get(ctx: click.Context) -> None:
    """Show current configuration."""
    cfg = ctx.obj["config"]

    if ctx.obj.get("json"):
        from sourcebot_cli.output import render_json

        render_json(
            {
                "endpoint": cfg.endpoint,
                "token": cfg.masked_token(),
                "ca_bundle": cfg.ca_bundle,
                "insecure": cfg.insecure,
                "default_format": cfg.default_format,
                "color": cfg.color,
            }
        )
        return

    click.echo(f"endpoint:  {cfg.endpoint or '(not set)'}")
    click.echo(f"token:     {cfg.masked_token()}")
    if cfg.ca_bundle:
        click.echo(f"ca_bundle: {cfg.ca_bundle}")
    if cfg.insecure:
        click.echo("insecure:  true")
    if cfg.default_format:
        click.echo(f"format:    {cfg.default_format}")
    click.echo(f"color:     {cfg.color}")


@config.command("path")
def config_path_cmd() -> None:
    """Print the config file path."""
    click.echo(str(config_path()))
