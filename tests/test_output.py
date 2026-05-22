from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import click
import pytest

from sourcebot_cli.output import _coerce_items, render


def _make_ctx(*, json_mode: bool = False, fmt: str | None = None) -> click.Context:
    """Build a Click Context with the expected obj dict."""
    ctx = click.Context(click.Command("test"))
    ctx.ensure_object(dict)
    ctx.obj["json"] = json_mode
    if fmt is not None:
        ctx.obj["format"] = fmt
    return ctx


class TestRender:
    def test_dispatches_to_json_mode(self, capsys: pytest.CaptureFixture[str]) -> None:
        ctx = _make_ctx(json_mode=True)
        text_formatter = MagicMock()
        data = {"name": "repo-a", "stars": 42}

        render(data, ctx=ctx, text_formatter=text_formatter)

        text_formatter.assert_not_called()
        captured = capsys.readouterr()
        parsed = json.loads(captured.out)
        assert parsed == data

    def test_dispatches_to_template_mode(self, capsys: pytest.CaptureFixture[str]) -> None:
        ctx = _make_ctx(fmt="{{ name }} ({{ stars }})")
        text_formatter = MagicMock()
        data = {"name": "repo-a", "stars": 42}

        render(data, ctx=ctx, text_formatter=text_formatter)

        text_formatter.assert_not_called()
        captured = capsys.readouterr()
        assert "repo-a (42)" in captured.out

    def test_dispatches_to_text_formatter(self) -> None:
        ctx = _make_ctx()
        text_formatter = MagicMock()
        data = {"name": "repo-a"}

        render(data, ctx=ctx, text_formatter=text_formatter)

        text_formatter.assert_called_once_with(data)

    def test_template_with_list_data(self, capsys: pytest.CaptureFixture[str]) -> None:
        ctx = _make_ctx(fmt="{{ name }}")
        data = [{"name": "alpha"}, {"name": "beta"}]

        render(data, ctx=ctx, text_formatter=MagicMock())

        captured = capsys.readouterr()
        lines = captured.out.strip().splitlines()
        assert lines == ["alpha", "beta"]

    def test_template_with_items_fn(self, capsys: pytest.CaptureFixture[str]) -> None:
        ctx = _make_ctx(fmt="{{ id }}")
        data = {"results": [{"id": 1}, {"id": 2}]}

        render(
            data,
            ctx=ctx,
            text_formatter=MagicMock(),
            items_fn=lambda d: d["results"],
        )

        captured = capsys.readouterr()
        lines = captured.out.strip().splitlines()
        assert lines == ["1", "2"]

    def test_invalid_template_raises_bad_parameter(self) -> None:
        ctx = _make_ctx(fmt="{{ {% invalid }}")

        with pytest.raises(click.BadParameter, match="Invalid format template"):
            render(
                {"x": 1},
                ctx=ctx,
                text_formatter=MagicMock(),
            )


class TestCoerceItems:
    def test_dict_wraps_in_list(self) -> None:
        result = _coerce_items({"a": 1})
        assert result == [{"a": 1}]

    def test_list_returned_as_is(self) -> None:
        data: list[dict[str, Any]] = [{"a": 1}, {"b": 2}]
        result = _coerce_items(data)
        assert result is data

    def test_other_types_wrapped_as_value(self) -> None:
        result = _coerce_items("hello")
        assert result == [{"value": "hello"}]

    def test_int_wrapped_as_value(self) -> None:
        result = _coerce_items(42)
        assert result == [{"value": 42}]
