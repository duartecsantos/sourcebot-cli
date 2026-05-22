"""Human-readable formatter for file tree output."""

from __future__ import annotations

from typing import Any

import click

# Box-drawing characters for tree rendering.
_PIPE = "│   "  # │
_TEE = "├── "  # ├──
_CORNER = "└── "  # └──
_SPACE = "    "


def format_tree(node: dict[str, Any], *, max_depth: int = 1) -> None:
    """Render a file tree in Unix ``tree`` style.

    Parameters
    ----------
    node:
        The root tree node from the SourceBot ``/api/tree`` response.
    max_depth:
        Maximum depth to render.  0 means unlimited.
    """
    name = node.get("name", "")
    if name:
        click.echo(click.style(name, bold=True))
    else:
        click.echo(click.style(".", bold=True))

    children = node.get("children", [])
    _render_children(children, prefix="", depth=1, max_depth=max_depth)


def _render_children(
    children: list[dict[str, Any]],
    *,
    prefix: str,
    depth: int,
    max_depth: int,
) -> None:
    """Recursively render child nodes with box-drawing connectors."""
    if max_depth and depth > max_depth:
        return

    # Sort: directories first, then alphabetical.
    sorted_children = sorted(children, key=lambda c: (c.get("type") != "tree", c.get("name", "")))

    for i, child in enumerate(sorted_children):
        is_last = i == len(sorted_children) - 1
        connector = _CORNER if is_last else _TEE
        extension = _SPACE if is_last else _PIPE

        name = child.get("name", "")
        is_dir = child.get("type") == "tree"

        if is_dir:
            click.echo(f"{prefix}{connector}{click.style(name, bold=True)}/")
        else:
            click.echo(f"{prefix}{connector}{name}")

        if is_dir:
            grandchildren = child.get("children", [])
            _render_children(
                grandchildren,
                prefix=prefix + extension,
                depth=depth + 1,
                max_depth=max_depth,
            )
