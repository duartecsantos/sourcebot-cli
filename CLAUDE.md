# sourcebot-cli

Python CLI for SourceBot. Lets developers search code, browse repos, read files, navigate symbols, and ask AI questions about their codebase from the terminal.

## Project layout

- `src/sourcebot_cli/` — main package (src layout, installed as `sourcebot_cli`)
- `src/sourcebot_cli/commands/` — one module per command group (search, repos, file, etc.)
- `src/sourcebot_cli/formatters/` — human-readable text formatters, one per output type
- `tests/` — pytest test suite mirroring the source structure

## Key patterns

- **Click** for the CLI framework. Root group in `cli.py`, commands registered via `cli.add_command()`.
- **Global flags** (`--json`, `-f`, `--verbose`, etc.) live on the root group and propagate via `ctx.obj`.
- **Output**: every command calls `output.render()` which dispatches to JSON, template, or text formatter.
- **HTTP client** (`client.py`): thin `httpx` wrapper. Lazy-initialized, injects auth, parses errors.
- **Config** (`config.py`): `~/.config/sourcebot/config.json`, overridden by env vars, overridden by CLI flags.
- **Errors** (`errors.py`): all API errors become typed `SourceBotError` subclasses with exit codes.

## Commands

```
sourcebot config {set,get,path}   — CLI configuration
sourcebot search <query>          — code search (blocking default, --stream for SSE)
sourcebot repos {list,show}       — repository listing
sourcebot file {read,tree,blame}  — file operations
sourcebot commits {list,show,diff,authors} — git history
sourcebot symbols {definitions,references} — symbol navigation
sourcebot ask <question>          — AI codebase Q&A
sourcebot api <METHOD> <path>     — raw API passthrough
sourcebot version                 — server version
sourcebot health                  — health check
```

## Running

```bash
pip install -e ".[dev]"    # editable install with dev deps
pytest                     # run tests
ruff check src/ tests/     # lint
ruff format src/ tests/    # format
mypy src/                  # type-check
```

## Conventions

- Python 3.10+ (use `X | Y` union syntax, not `Union[X, Y]`).
- All public functions have type annotations.
- No `print()` — use `click.echo()` for output, `click.echo(..., err=True)` for diagnostics.
- Exit codes: 0=success, 1=general error, 2=usage error, 3=auth error, 4=not found.
- Tests mock HTTP via `pytest-httpx`, invoke CLI via `click.testing.CliRunner`.
