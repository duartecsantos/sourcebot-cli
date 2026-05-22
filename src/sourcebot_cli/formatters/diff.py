"""Human-readable formatter for diff output."""

from __future__ import annotations

from typing import Any

import click


def format_diff(data: dict[str, Any]) -> None:
    """Render a structured diff in unified diff format with colours."""
    files = data.get("files", [])

    if not files:
        click.echo("No changes.")
        return

    for f in files:
        old_path = f.get("oldPath")
        new_path = f.get("newPath")

        # File header.
        if old_path and new_path and old_path != new_path:
            click.echo(click.style(f"--- {old_path}", fg="red"))
            click.echo(click.style(f"+++ {new_path}", fg="green"))
        elif old_path is None and new_path:
            click.echo(click.style("--- /dev/null", fg="red"))
            click.echo(click.style(f"+++ {new_path}", fg="green"))
        elif old_path and new_path is None:
            click.echo(click.style(f"--- {old_path}", fg="red"))
            click.echo(click.style("+++ /dev/null", fg="green"))
        else:
            path = old_path or new_path or "?"
            click.echo(click.style(f"--- {path}", fg="red"))
            click.echo(click.style(f"+++ {path}", fg="green"))

        for hunk in f.get("hunks", []):
            old_range = hunk.get("oldRange", {})
            new_range = hunk.get("newRange", {})
            heading = hunk.get("heading", "")

            hunk_header = (
                f"@@ -{old_range.get('start', 0)},{old_range.get('lines', 0)} "
                f"+{new_range.get('start', 0)},{new_range.get('lines', 0)} @@"
            )
            if heading:
                hunk_header += f" {heading}"
            click.echo(click.style(hunk_header, fg="cyan"))

            body = hunk.get("body", "")
            for line in body.splitlines():
                if line.startswith("+"):
                    click.echo(click.style(line, fg="green"))
                elif line.startswith("-"):
                    click.echo(click.style(line, fg="red"))
                else:
                    click.echo(line)

        click.echo()
