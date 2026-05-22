# sourcebot-cli

A command-line interface for [SourceBot](https://sourcebot.dev) — search code, browse repositories, navigate symbols, and ask AI questions about your codebase, all from the terminal.

## Installation

```bash
pipx install git+https://github.com/duartecsantos/sourcebot-cli.git
```

## Quick start

Configure the CLI with your SourceBot instance URL and API key (create one in **Settings > API Keys** in the SourceBot web UI):

```bash
sourcebot config set --endpoint https://sourcebot.example.com --token <your-api-key>
```

Then search:

```bash
sourcebot search "authenticate"
```

## Commands

| Command | Description |
|---------|-------------|
| `sourcebot search <query>` | Search code across all indexed repositories |
| `sourcebot repos list` | List indexed repositories |
| `sourcebot repos show <repo>` | Show details for a single repository |
| `sourcebot file read <repo> <path>` | Read a file's contents |
| `sourcebot file tree <repo> [path]` | List a directory tree |
| `sourcebot file blame <repo> <path>` | Show file blame annotations |
| `sourcebot commits list <repo>` | List commits |
| `sourcebot commits show <repo> <ref>` | Show a single commit's details |
| `sourcebot commits diff <repo> <base> <head>` | Show diff between two refs |
| `sourcebot commits authors <repo>` | List commit authors ranked by commit count |
| `sourcebot symbols definitions <name>` | Find where a symbol is defined |
| `sourcebot symbols references <name>` | Find all references to a symbol |
| `sourcebot ask <question>` | Ask the AI assistant about your codebase |
| `sourcebot ask --list-models` | List configured language models |
| `sourcebot api <METHOD> <path> [body]` | Raw API passthrough |
| `sourcebot version` | Show the connected server's version |
| `sourcebot health` | Check server health (exit 0 if ok) |
| `sourcebot config set` | Set endpoint and/or API token |
| `sourcebot config get` | Show current configuration |
| `sourcebot config path` | Print the config file path |

## Output modes

Every command supports three output modes:

**Default (text)** — human-readable, colored output for the terminal.

**JSON** (`--json`) — full structured JSON, suitable for piping to `jq` or other tools.

**Custom format** (`-f <template>`) — Jinja2 template string for extracting specific fields:

```bash
sourcebot search "TODO" -f "{{repo}}:{{file}}:{{line}}"
sourcebot repos list -f "{{repoName}} ({{codeHostType}})"
sourcebot commits list my-repo -f "{{hash[:8]}} {{authorName}}: {{message}}"
```

## Configuration

The CLI reads configuration from (highest to lowest priority):

1. CLI flags (`--endpoint`, `--token`, `--ca-bundle`, `--insecure`)
2. Environment variables (`SOURCEBOT_ENDPOINT`, `SOURCEBOT_TOKEN`, `SOURCEBOT_CA_BUNDLE`, `SOURCEBOT_INSECURE`)
3. Config file (`~/.config/sourcebot/config.json`, override path with `SOURCEBOT_CONFIG_PATH`)

### Self-signed certificates

If your SourceBot instance uses a self-signed certificate or an internal CA, you can either provide the CA bundle or disable verification entirely:

```bash
# Option A: point to your CA certificate (recommended)
sourcebot config set --ca-bundle /path/to/internal-ca.pem

# Option B: disable SSL verification
sourcebot -k health
# or persistently via env var:
export SOURCEBOT_INSECURE=1
```

## Known limitations

**Search results are always capped.** SourceBot's search engine (Zoekt) requires a hard match ceiling on every query — there is no "return all matches" mode. The CLI defaults to 10,000 matches (matching the server's `DEFAULT_MAX_MATCH_COUNT`). Use `--matches N` to adjust the limit. The summary footer indicates whether results were exhaustive. See the [search syntax reference](https://docs.sourcebot.dev/docs/features/search/syntax-reference) for the full query language.
