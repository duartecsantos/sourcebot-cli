"""Root Click group and global flag definitions.

This module wires together every command group and provides the shared
context object that all sub-commands rely on (client, output mode, etc.).
"""

from __future__ import annotations

import sys
from typing import Any

import click

from sourcebot_cli.config import load_config
from sourcebot_cli.errors import EXIT_GENERAL_ERROR, EXIT_USAGE_ERROR, SourceBotError


def _build_client(ctx: click.Context) -> Any:
    """Lazily build and cache a :class:`SourceBotClient` on the context."""
    from sourcebot_cli.client import SourceBotClient

    obj: dict[str, Any] = ctx.ensure_object(dict)
    if "client" not in obj:
        obj["client"] = SourceBotClient(
            obj["config"],
            timeout=obj.get("timeout", 30),
            verbose=obj.get("verbose", False),
        )
    return obj["client"]


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.option(
    "--json",
    "use_json",
    is_flag=True,
    default=False,
    help="Output full JSON response.",
)
@click.option(
    "-f",
    "--format",
    "fmt",
    type=str,
    default=None,
    help="Jinja2 template string for custom output formatting.",
)
@click.option(
    "-e",
    "--endpoint",
    type=str,
    default=None,
    envvar="SOURCEBOT_ENDPOINT",
    help="Override the SourceBot instance URL.",
)
@click.option(
    "-t",
    "--token",
    type=str,
    default=None,
    envvar="SOURCEBOT_TOKEN",
    help="Override the API token.",
)
@click.option(
    "--no-color",
    is_flag=True,
    default=False,
    envvar="NO_COLOR",
    help="Disable coloured output.",
)
@click.option(
    "-v",
    "--verbose",
    is_flag=True,
    default=False,
    help="Show HTTP request/response details on stderr.",
)
@click.option(
    "--timeout",
    type=click.IntRange(min=1),
    default=30,
    show_default=True,
    help="HTTP timeout in seconds.",
)
@click.option(
    "-k",
    "--insecure",
    is_flag=True,
    default=False,
    help="Disable SSL certificate verification.",
)
@click.option(
    "--ca-bundle",
    type=click.Path(exists=True),
    default=None,
    help="Path to a CA certificate bundle (.pem) for SSL verification.",
)
@click.pass_context
def cli(
    ctx: click.Context,
    use_json: bool,
    fmt: str | None,
    endpoint: str | None,
    token: str | None,
    no_color: bool,
    verbose: bool,
    timeout: int,
    insecure: bool,
    ca_bundle: str | None,
) -> None:
    """SourceBot CLI — search code, browse repos, and ask your codebase."""
    ctx.ensure_object(dict)

    # Resolve configuration (file → env → flags).
    try:
        cfg = load_config(
            cli_endpoint=endpoint,
            cli_token=token,
            cli_ca_bundle=ca_bundle,
            cli_insecure=insecure,
        )
    except Exception as exc:
        click.echo(f"Error loading config: {exc}", err=True)
        ctx.exit(EXIT_GENERAL_ERROR)
        return

    ctx.obj["config"] = cfg
    ctx.obj["json"] = use_json
    ctx.obj["format"] = fmt or cfg.default_format
    ctx.obj["no_color"] = no_color
    ctx.obj["verbose"] = verbose
    ctx.obj["timeout"] = timeout
    ctx.obj["get_client"] = lambda: _build_client(ctx)

    # Disable Rich/click colours when requested.
    if no_color:
        ctx.color = False


def handle_errors(fn):  # type: ignore[no-untyped-def]
    """Decorator that catches :class:`SourceBotError` and exits cleanly."""
    import functools

    @functools.wraps(fn)
    @click.pass_context
    def wrapper(ctx: click.Context, *args: Any, **kwargs: Any) -> Any:
        try:
            return ctx.invoke(fn, *args, **kwargs)
        except SourceBotError as exc:
            click.echo(f"Error: {exc}", err=True)
            ctx.exit(exc.exit_code)
        except ValueError as exc:
            # Config validation errors (missing endpoint/token).
            click.echo(f"Error: {exc}", err=True)
            ctx.exit(EXIT_USAGE_ERROR)
        except click.exceptions.Exit:
            raise
        except Exception as exc:
            click.echo(f"Unexpected error: {exc}", err=True)
            if ctx.ensure_object(dict).get("verbose"):
                import traceback

                traceback.print_exc(file=sys.stderr)
            ctx.exit(EXIT_GENERAL_ERROR)

    return wrapper


# ---------------------------------------------------------------------------
# Register sub-commands
# ---------------------------------------------------------------------------

from sourcebot_cli.commands.api import api  # noqa: E402
from sourcebot_cli.commands.ask import ask  # noqa: E402
from sourcebot_cli.commands.commits import commits  # noqa: E402
from sourcebot_cli.commands.config_cmd import config  # noqa: E402
from sourcebot_cli.commands.file import file  # noqa: E402
from sourcebot_cli.commands.health import health  # noqa: E402
from sourcebot_cli.commands.repos import repos  # noqa: E402
from sourcebot_cli.commands.search import search  # noqa: E402
from sourcebot_cli.commands.symbols import symbols  # noqa: E402
from sourcebot_cli.commands.version import version  # noqa: E402

cli.add_command(config)
cli.add_command(search)  # type: ignore[has-type]
cli.add_command(repos)  # type: ignore[has-type]
cli.add_command(file)  # type: ignore[has-type]
cli.add_command(commits)  # type: ignore[has-type]
cli.add_command(symbols)  # type: ignore[has-type]
cli.add_command(ask)  # type: ignore[has-type]
cli.add_command(api)  # type: ignore[has-type]
cli.add_command(version)  # type: ignore[has-type]
cli.add_command(health)  # type: ignore[has-type]
