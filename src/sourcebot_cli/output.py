"""Centralised output engine: JSON, Jinja2 templates, and text formatters.

Every command delegates its final rendering to :func:`render`, which inspects
the global flags (``--json`` / ``-f``) on the Click context and dispatches
accordingly.  Text formatters live in :mod:`sourcebot_cli.formatters`.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from typing import Any

import click
from jinja2 import BaseLoader, TemplateSyntaxError
from jinja2.sandbox import SandboxedEnvironment

# Shared Jinja2 environment — sandboxed (blocks unsafe attribute access).
_jinja_env = SandboxedEnvironment(loader=BaseLoader(), keep_trailing_newline=True)

# Register custom filters.
_jinja_env.filters["json"] = lambda v: json.dumps(v, default=str)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def render(
    data: Any,
    *,
    ctx: click.Context,
    text_formatter: Callable[..., None],
    items_fn: Callable[[Any], Sequence[dict[str, Any]]] | None = None,
) -> None:
    """Render *data* according to the active output mode.

    Parameters
    ----------
    data:
        The raw API response (usually a dict or list).
    ctx:
        The Click context carrying global flags in ``ctx.obj``.
    text_formatter:
        Callable that writes human-readable output to stdout.
        Signature: ``text_formatter(data)``.
    items_fn:
        Optional callable that extracts an iterable of dicts from *data*
        for ``-f`` template rendering.  Each dict is passed to the template
        as top-level variables.  If ``None``, *data* itself is treated as
        the template context (must be a dict or list of dicts).
    """
    obj: dict[str, Any] = ctx.ensure_object(dict)

    if obj.get("json"):
        _render_json(data)
        return

    fmt: str | None = obj.get("format")
    if fmt:
        items = items_fn(data) if items_fn else _coerce_items(data)
        _render_template(fmt, items)
        return

    text_formatter(data)


def render_json(data: Any) -> None:
    """Convenience: emit *data* as pretty-printed JSON."""
    _render_json(data)


# ---------------------------------------------------------------------------
# Internal renderers
# ---------------------------------------------------------------------------


def _render_json(data: Any) -> None:
    click.echo(json.dumps(data, indent=2, default=str))


def _render_template(template_str: str, items: Sequence[dict[str, Any]]) -> None:
    try:
        tpl = _jinja_env.from_string(template_str)
    except TemplateSyntaxError as exc:
        raise click.BadParameter(
            f"Invalid format template: {exc.message}",
            param_hint="'-f'",
        ) from exc

    for item in items:
        click.echo(tpl.render(item))


def _coerce_items(data: Any) -> Sequence[dict[str, Any]]:
    """Best-effort coercion of *data* to a list of dicts for templates."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return [data]
    return [{"value": data}]
