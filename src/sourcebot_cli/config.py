"""CLI configuration: load, save, and resolve settings.

Resolution order (highest priority first):
  1. CLI flags (--endpoint, --token)
  2. Environment variables (SOURCEBOT_ENDPOINT, SOURCEBOT_TOKEN)
  3. Config file (~/.config/sourcebot/config.json)
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_ENV_ENDPOINT = "SOURCEBOT_ENDPOINT"
_ENV_TOKEN = "SOURCEBOT_TOKEN"  # noqa: S105
_ENV_CONFIG_PATH = "SOURCEBOT_CONFIG_PATH"
_ENV_CA_BUNDLE = "SOURCEBOT_CA_BUNDLE"
_ENV_INSECURE = "SOURCEBOT_INSECURE"

_DEFAULT_CONFIG_DIR = Path.home() / ".config" / "sourcebot"
_DEFAULT_CONFIG_FILE = "config.json"


def config_path() -> Path:
    """Return the resolved config file path."""
    override = os.environ.get(_ENV_CONFIG_PATH)
    if override:
        return Path(override)
    return _DEFAULT_CONFIG_DIR / _DEFAULT_CONFIG_FILE


@dataclass(slots=True)
class Config:
    """Resolved CLI configuration."""

    endpoint: str | None = None
    token: str | None = None
    ca_bundle: str | None = None
    insecure: bool = False
    default_format: str | None = None
    color: str = "auto"

    # Tracks which source provided each value, for diagnostics.
    _sources: dict[str, str] = field(default_factory=dict, repr=False)

    def require_endpoint(self) -> str:
        """Return the endpoint or raise with a helpful message."""
        if not self.endpoint:
            msg = (
                "No SourceBot endpoint configured. Set one with:\n"
                "  sourcebot config set --endpoint https://sourcebot.example.com\n"
                f"or export {_ENV_ENDPOINT}=https://sourcebot.example.com"
            )
            raise ValueError(msg)
        return self.endpoint

    def require_token(self) -> str:
        """Return the token or raise with a helpful message."""
        if not self.token:
            msg = (
                "No API token configured. Set one with:\n"
                "  sourcebot config set --token <your-api-key>\n"
                f"or export {_ENV_TOKEN}=<your-api-key>"
            )
            raise ValueError(msg)
        return self.token

    def masked_token(self) -> str:
        """Return the token with all but the last 4 characters masked."""
        if not self.token:
            return "(not set)"
        if len(self.token) <= 4:
            return "****"
        return "*" * (len(self.token) - 4) + self.token[-4:]


def load_config(
    *,
    cli_endpoint: str | None = None,
    cli_token: str | None = None,
    cli_ca_bundle: str | None = None,
    cli_insecure: bool = False,
) -> Config:
    """Build a fully resolved Config by merging file, env, and CLI values."""
    cfg = Config()

    # Layer 1: config file.
    _load_file_into(cfg)

    # Layer 2: environment variables (override file values).
    env_endpoint = os.environ.get(_ENV_ENDPOINT)
    if env_endpoint:
        cfg.endpoint = env_endpoint
        cfg._sources["endpoint"] = "env"

    env_token = os.environ.get(_ENV_TOKEN)
    if env_token:
        cfg.token = env_token
        cfg._sources["token"] = "env"  # noqa: S105

    env_ca_bundle = os.environ.get(_ENV_CA_BUNDLE)
    if env_ca_bundle:
        cfg.ca_bundle = env_ca_bundle
        cfg._sources["ca_bundle"] = "env"

    env_insecure = os.environ.get(_ENV_INSECURE, "").lower()
    if env_insecure in ("1", "true", "yes"):
        cfg.insecure = True
        cfg._sources["insecure"] = "env"

    # Layer 3: CLI flags (override everything).
    if cli_endpoint is not None:
        cfg.endpoint = cli_endpoint
        cfg._sources["endpoint"] = "flag"

    if cli_token is not None:
        cfg.token = cli_token
        cfg._sources["token"] = "flag"  # noqa: S105

    if cli_ca_bundle is not None:
        cfg.ca_bundle = cli_ca_bundle
        cfg._sources["ca_bundle"] = "flag"

    if cli_insecure:
        cfg.insecure = True
        cfg._sources["insecure"] = "flag"

    # Normalise: strip trailing slash from endpoint.
    if cfg.endpoint:
        cfg.endpoint = cfg.endpoint.rstrip("/")

    return cfg


def save_config(
    *,
    endpoint: str | None = None,
    token: str | None = None,
    ca_bundle: str | None = None,
) -> Path:
    """Persist values to the config file (merges with existing)."""
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    existing = _read_file(path)

    if endpoint is not None:
        existing["endpoint"] = endpoint.rstrip("/")
    if token is not None:
        existing["token"] = token
    if ca_bundle is not None:
        existing["ca_bundle"] = ca_bundle

    path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")

    # Restrict permissions: owner read/write only.
    path.chmod(0o600)

    return path


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _read_file(path: Path) -> dict[str, Any]:
    """Read and parse the config file, returning {} if missing or invalid."""
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))  # type: ignore[no-any-return]
    except (json.JSONDecodeError, OSError):
        return {}


def _load_file_into(cfg: Config) -> None:
    """Populate *cfg* from the config file."""
    data = _read_file(config_path())
    if not data:
        return

    if "endpoint" in data and isinstance(data["endpoint"], str):
        cfg.endpoint = data["endpoint"]
        cfg._sources["endpoint"] = "file"

    if "token" in data and isinstance(data["token"], str):
        cfg.token = data["token"]
        cfg._sources["token"] = "file"  # noqa: S105

    if "ca_bundle" in data and isinstance(data["ca_bundle"], str):
        cfg.ca_bundle = data["ca_bundle"]
        cfg._sources["ca_bundle"] = "file"

    if "insecure" in data and isinstance(data["insecure"], bool):
        cfg.insecure = data["insecure"]
        cfg._sources["insecure"] = "file"

    if "default_format" in data and isinstance(data["default_format"], str):
        cfg.default_format = data["default_format"]

    if "color" in data and isinstance(data["color"], str):
        cfg.color = data["color"]
