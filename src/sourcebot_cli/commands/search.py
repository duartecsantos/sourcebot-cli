"""``sourcebot search`` — code search across indexed repositories."""

from __future__ import annotations

from typing import Any

import click

from sourcebot_cli.cli import handle_errors
from sourcebot_cli.errors import EXIT_GENERAL_ERROR
from sourcebot_cli.output import render


@click.command()
@click.argument("query")
@click.option("-r", "--regex", is_flag=True, default=False, help="Enable regex mode.")
@click.option(
    "-s",
    "--case-sensitive",
    is_flag=True,
    default=False,
    help="Case-sensitive search.",
)
@click.option(
    "-n",
    "--matches",
    type=click.IntRange(min=1),
    default=10_000,
    show_default=True,
    help="Max number of matches to return.",
)
@click.option(
    "-C",
    "--context-lines",
    type=click.IntRange(min=0),
    default=3,
    show_default=True,
    help="Context lines around each match.",
)
@click.option("-w", "--whole", is_flag=True, default=False, help="Match whole file content.")
@click.option("--repo", type=str, default=None, help="Filter by repository name.")
@click.option("--lang", type=str, default=None, help="Filter by language.")
@click.option(
    "--file",
    "file_pattern",
    type=str,
    default=None,
    help="Filter by file path pattern.",
)
@click.option(
    "--stream",
    is_flag=True,
    default=False,
    help="Stream results via SSE (progressive output).",
)
@handle_errors
@click.pass_context
def search(
    ctx: click.Context,
    query: str,
    regex: bool,
    case_sensitive: bool,
    matches: int,
    context_lines: int,
    whole: bool,
    repo: str | None,
    lang: str | None,
    file_pattern: str | None,
    stream: bool,
) -> None:
    """Search code across all indexed repositories.

    Supports the full SourceBot query syntax including filters:
    repo:, lang:, file:, sym:, rev:, and boolean operators.

    \b
    Examples:
      sourcebot search "authenticate"
      sourcebot search "TODO" --repo my-org/my-repo --lang python
      sourcebot search "func.*Handler" --regex
      sourcebot search "auth" -f "{{repo}}:{{file}}:{{line}}"
    """
    # Prepend convenience filter flags into the query string.
    q = _build_query(query, repo=repo, lang=lang, file_pattern=file_pattern)

    client = ctx.obj["get_client"]()

    body: dict[str, Any] = {
        "query": q,
        "matches": matches,
        "contextLines": context_lines,
        "whole": whole,
        "isRegexEnabled": regex,
        "isCaseSensitivityEnabled": case_sensitive,
    }

    if stream:
        _do_streaming_search(ctx, client, body)
    else:
        _do_blocking_search(ctx, client, body)


def _do_blocking_search(ctx: click.Context, client: Any, body: dict[str, Any]) -> None:
    """Execute a blocking search via POST /api/search."""
    from sourcebot_cli.formatters.search import format_search_results

    resp = client.post("/api/search", json_body=body)
    data = resp.json()

    render(
        data,
        ctx=ctx,
        text_formatter=format_search_results,
        items_fn=_search_items,
    )


def _do_streaming_search(ctx: click.Context, client: Any, body: dict[str, Any]) -> None:
    """Execute a streaming search via POST /api/stream_search (SSE)."""
    from sourcebot_cli.formatters.search import format_search_chunk, format_search_footer
    from sourcebot_cli.output import render_json

    use_json = ctx.obj.get("json", False)
    fmt = ctx.obj.get("format")

    # When --json is combined with --stream, accumulate and emit at the end.
    accumulated_files: list[dict[str, Any]] = []
    accumulated_repo_info: dict[int, dict[str, Any]] = {}
    final_stats: dict[str, Any] = {}
    is_exhaustive = False

    for event in client.stream_sse("/api/stream_search", json_body=body, timeout=120):
        event_type = event.get("type")

        if event_type == "chunk":
            files = event.get("files", [])
            repo_info = event.get("repositoryInfo", [])

            if use_json:
                accumulated_files.extend(files)
                for ri in repo_info:
                    accumulated_repo_info[ri["id"]] = ri
            elif fmt:
                from sourcebot_cli.output import _jinja_env

                tpl = _jinja_env.from_string(fmt)
                for item in _extract_items_from_files(files):
                    click.echo(tpl.render(item))
            else:
                format_search_chunk(files)

        elif event_type == "final":
            final_stats = event.get("accumulatedStats", {})
            is_exhaustive = event.get("isSearchExhaustive", False)

        elif event_type == "error":
            error = event.get("error", {})
            msg = error.get("message", "Unknown streaming error")
            click.echo(f"Error: {msg}", err=True)
            ctx.exit(EXIT_GENERAL_ERROR)
            return

    if use_json:
        render_json(
            {
                "stats": final_stats,
                "files": accumulated_files,
                "repositoryInfo": list(accumulated_repo_info.values()),
                "isSearchExhaustive": is_exhaustive,
            }
        )
    elif not fmt:
        format_search_footer(final_stats, is_exhaustive)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _build_query(
    base: str,
    *,
    repo: str | None,
    lang: str | None,
    file_pattern: str | None,
) -> str:
    """Prepend convenience filter flags to the base query."""
    parts: list[str] = []
    if repo:
        parts.append(f"repo:{repo}")
    if lang:
        parts.append(f"lang:{lang}")
    if file_pattern:
        parts.append(f"file:{file_pattern}")
    parts.append(base)
    return " ".join(parts)


def _search_items(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract flat items from the search response for ``-f`` templates."""
    return _extract_items_from_files(data.get("files", []))


def _extract_items_from_files(files: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Flatten search result files into per-match dicts for templates."""
    items: list[dict[str, Any]] = []
    for f in files:
        for chunk in f.get("chunks", []):
            start_line = chunk.get("contentStart", {}).get("lineNumber", 0)
            for match_range in chunk.get("matchRanges", []):
                items.append(
                    {
                        "file": f.get("fileName", {}).get("text", ""),
                        "repo": f.get("repository", ""),
                        "language": f.get("language", ""),
                        "line": match_range.get("start", {}).get("lineNumber", start_line),
                        "content": chunk.get("content", "").strip(),
                        "webUrl": f.get("webUrl", ""),
                        "branch": ", ".join(f.get("branches", [])),
                    }
                )
    return items
