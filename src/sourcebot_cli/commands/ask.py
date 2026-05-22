"""``sourcebot ask`` — AI-powered codebase Q&A.

Uses the blocking ``/api/chat/blocking`` endpoint which creates a chat
session, runs the agent to completion, and returns the final answer.
"""

from __future__ import annotations

from typing import Any

import click

from sourcebot_cli.cli import handle_errors
from sourcebot_cli.errors import EXIT_USAGE_ERROR


@click.command()
@click.argument("question", required=False, default=None)
@click.option(
    "--repo",
    "repos",
    multiple=True,
    help="Scope the question to specific repositories (repeatable).",
)
@click.option(
    "--model",
    type=str,
    default=None,
    help="Language model as 'provider/model' (e.g. 'anthropic/claude-sonnet-4-20250514').",
)
@click.option(
    "--list-models",
    is_flag=True,
    default=False,
    help="List configured language models and exit.",
)
@handle_errors
@click.pass_context
def ask(
    ctx: click.Context,
    question: str | None,
    repos: tuple[str, ...],
    model: str | None,
    list_models: bool,
) -> None:
    """Ask the AI assistant about your codebase.

    Sends the question to the SourceBot AI agent and prints the answer.
    The chat session is persisted on the server so you can view the full
    conversation (including tool calls) in the web UI via the returned URL.

    \b
    Examples:
      sourcebot ask "How does authentication work?"
      sourcebot ask "What does the search endpoint do?" --repo my-org/repo
      sourcebot ask "Explain it" --model anthropic/claude-sonnet-4-20250514
      sourcebot ask --list-models
    """
    client = ctx.obj["get_client"]()
    use_json = ctx.obj.get("json", False)

    if list_models:
        _list_models(ctx, client, use_json)
        return

    if not question:
        click.echo("Error: missing argument 'QUESTION'.", err=True)
        ctx.exit(EXIT_USAGE_ERROR)
        return

    body: dict[str, Any] = {"query": question}
    if repos:
        body["repos"] = list(repos)
    if model:
        body["languageModel"] = _parse_model(ctx, model)

    resp = client.post("/api/chat/blocking", json_body=body, timeout=300)
    data = resp.json()

    if use_json:
        from sourcebot_cli.output import render_json

        render_json(data)
    else:
        click.echo(data.get("answer", ""))
        chat_url = data.get("chatUrl")
        if chat_url:
            click.echo(f"\nView conversation: {chat_url}", err=True)


def _parse_model(ctx: click.Context, model: str) -> dict[str, str]:
    """Parse a ``provider/model`` string into the API schema."""
    if "/" not in model:
        click.echo(
            f"Error: --model must be 'provider/model' "
            f"(e.g. 'anthropic/claude-sonnet-4-20250514'), got '{model}'.",
            err=True,
        )
        ctx.exit(EXIT_USAGE_ERROR)
        # Unreachable, but keeps the return type clean for the caller.
        raise SystemExit(EXIT_USAGE_ERROR)
    provider, model_id = model.split("/", 1)
    return {"provider": provider, "model": model_id}


def _list_models(ctx: click.Context, client: Any, use_json: bool) -> None:
    """Fetch and display configured language models."""
    resp = client.get("/api/models")
    models = resp.json()

    if use_json:
        from sourcebot_cli.output import render_json

        render_json(models)
    else:
        if not models:
            click.echo("No language models configured on the server.")
            return
        for m in models:
            provider = m.get("provider", "?")
            model_id = m.get("model", "?")
            name = m.get("displayName")
            label = f"  {provider}/{model_id}"
            if name:
                label += f"  ({name})"
            click.echo(label)
