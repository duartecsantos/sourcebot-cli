from __future__ import annotations

import json
from pathlib import Path

import pytest

from sourcebot_cli.config import Config, config_path, load_config, save_config


class TestConfigPath:
    def test_returns_default_xdg_path(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("SOURCEBOT_CONFIG_PATH", raising=False)
        result = config_path()
        assert result == Path.home() / ".config" / "sourcebot" / "config.json"

    def test_respects_env_var(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", "/tmp/custom/config.json")
        result = config_path()
        assert result == Path("/tmp/custom/config.json")


class TestLoadConfig:
    def test_reads_from_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        cfg_file = tmp_path / "config.json"
        cfg_file.write_text(
            json.dumps({"endpoint": "https://sb.example.com", "token": "file-tok"})
        )
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))
        monkeypatch.delenv("SOURCEBOT_ENDPOINT", raising=False)
        monkeypatch.delenv("SOURCEBOT_TOKEN", raising=False)

        cfg = load_config()
        assert cfg.endpoint == "https://sb.example.com"
        assert cfg.token == "file-tok"

    def test_env_vars_override_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        cfg_file = tmp_path / "config.json"
        cfg_file.write_text(
            json.dumps({"endpoint": "https://file.example.com", "token": "file-tok"})
        )
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))
        monkeypatch.setenv("SOURCEBOT_ENDPOINT", "https://env.example.com")
        monkeypatch.setenv("SOURCEBOT_TOKEN", "env-tok")

        cfg = load_config()
        assert cfg.endpoint == "https://env.example.com"
        assert cfg.token == "env-tok"

    def test_cli_args_override_env_vars(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cfg_file = tmp_path / "config.json"
        cfg_file.write_text(json.dumps({}))
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))
        monkeypatch.setenv("SOURCEBOT_ENDPOINT", "https://env.example.com")
        monkeypatch.setenv("SOURCEBOT_TOKEN", "env-tok")

        cfg = load_config(cli_endpoint="https://cli.example.com", cli_token="cli-tok")
        assert cfg.endpoint == "https://cli.example.com"
        assert cfg.token == "cli-tok"

    def test_strips_trailing_slash(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        cfg_file = tmp_path / "config.json"
        cfg_file.write_text(json.dumps({}))
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))
        monkeypatch.delenv("SOURCEBOT_ENDPOINT", raising=False)
        monkeypatch.delenv("SOURCEBOT_TOKEN", raising=False)

        cfg = load_config(cli_endpoint="https://sb.example.com///")
        assert cfg.endpoint == "https://sb.example.com"

    def test_returns_none_fields_when_nothing_set(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cfg_file = tmp_path / "config.json"
        cfg_file.write_text(json.dumps({}))
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))
        monkeypatch.delenv("SOURCEBOT_ENDPOINT", raising=False)
        monkeypatch.delenv("SOURCEBOT_TOKEN", raising=False)
        monkeypatch.delenv("SOURCEBOT_CA_BUNDLE", raising=False)
        monkeypatch.delenv("SOURCEBOT_INSECURE", raising=False)

        cfg = load_config()
        assert cfg.endpoint is None
        assert cfg.token is None
        assert cfg.ca_bundle is None
        assert cfg.insecure is False

    def test_ca_bundle_from_file(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        cfg_file = tmp_path / "config.json"
        cfg_file.write_text(json.dumps({"ca_bundle": "/path/to/ca.pem"}))
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))
        monkeypatch.delenv("SOURCEBOT_ENDPOINT", raising=False)
        monkeypatch.delenv("SOURCEBOT_TOKEN", raising=False)
        monkeypatch.delenv("SOURCEBOT_CA_BUNDLE", raising=False)
        monkeypatch.delenv("SOURCEBOT_INSECURE", raising=False)

        cfg = load_config()
        assert cfg.ca_bundle == "/path/to/ca.pem"

    def test_ca_bundle_env_overrides_file(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cfg_file = tmp_path / "config.json"
        cfg_file.write_text(json.dumps({"ca_bundle": "/file/ca.pem"}))
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))
        monkeypatch.setenv("SOURCEBOT_CA_BUNDLE", "/env/ca.pem")
        monkeypatch.delenv("SOURCEBOT_ENDPOINT", raising=False)
        monkeypatch.delenv("SOURCEBOT_TOKEN", raising=False)
        monkeypatch.delenv("SOURCEBOT_INSECURE", raising=False)

        cfg = load_config()
        assert cfg.ca_bundle == "/env/ca.pem"

    def test_ca_bundle_cli_overrides_env(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cfg_file = tmp_path / "config.json"
        cfg_file.write_text(json.dumps({}))
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))
        monkeypatch.setenv("SOURCEBOT_CA_BUNDLE", "/env/ca.pem")
        monkeypatch.delenv("SOURCEBOT_ENDPOINT", raising=False)
        monkeypatch.delenv("SOURCEBOT_TOKEN", raising=False)
        monkeypatch.delenv("SOURCEBOT_INSECURE", raising=False)

        cfg = load_config(cli_ca_bundle="/cli/ca.pem")
        assert cfg.ca_bundle == "/cli/ca.pem"

    def test_insecure_from_env(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        cfg_file = tmp_path / "config.json"
        cfg_file.write_text(json.dumps({}))
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))
        monkeypatch.setenv("SOURCEBOT_INSECURE", "1")
        monkeypatch.delenv("SOURCEBOT_ENDPOINT", raising=False)
        monkeypatch.delenv("SOURCEBOT_TOKEN", raising=False)
        monkeypatch.delenv("SOURCEBOT_CA_BUNDLE", raising=False)

        cfg = load_config()
        assert cfg.insecure is True

    def test_insecure_cli_flag(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        cfg_file = tmp_path / "config.json"
        cfg_file.write_text(json.dumps({}))
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))
        monkeypatch.delenv("SOURCEBOT_ENDPOINT", raising=False)
        monkeypatch.delenv("SOURCEBOT_TOKEN", raising=False)
        monkeypatch.delenv("SOURCEBOT_CA_BUNDLE", raising=False)
        monkeypatch.delenv("SOURCEBOT_INSECURE", raising=False)

        cfg = load_config(cli_insecure=True)
        assert cfg.insecure is True


class TestSaveConfig:
    def test_creates_file_with_restricted_permissions(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cfg_file = tmp_path / "subdir" / "config.json"
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))

        path = save_config(endpoint="https://sb.example.com", token="secret")

        assert path.exists()
        mode = path.stat().st_mode & 0o777
        assert mode == 0o600

        data = json.loads(path.read_text())
        assert data["endpoint"] == "https://sb.example.com"
        assert data["token"] == "secret"

    def test_merges_with_existing(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        cfg_file = tmp_path / "config.json"
        cfg_file.write_text(
            json.dumps({"endpoint": "https://old.example.com", "token": "old-tok"})
        )
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))

        save_config(endpoint="https://new.example.com")

        data = json.loads(cfg_file.read_text())
        assert data["endpoint"] == "https://new.example.com"
        assert data["token"] == "old-tok"

    def test_saves_ca_bundle(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        cfg_file = tmp_path / "config.json"
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))

        save_config(ca_bundle="/path/to/ca.pem")

        data = json.loads(cfg_file.read_text())
        assert data["ca_bundle"] == "/path/to/ca.pem"

    def test_strips_trailing_slash_on_save(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cfg_file = tmp_path / "config.json"
        monkeypatch.setenv("SOURCEBOT_CONFIG_PATH", str(cfg_file))

        save_config(endpoint="https://sb.example.com/")

        data = json.loads(cfg_file.read_text())
        assert data["endpoint"] == "https://sb.example.com"


class TestConfigModel:
    def test_masked_token_hides_all_but_last_4(self) -> None:
        cfg = Config(token="sk-abcdefgh1234")
        assert cfg.masked_token() == "***********1234"

    def test_masked_token_short_token(self) -> None:
        cfg = Config(token="ab")
        assert cfg.masked_token() == "****"

    def test_masked_token_not_set(self) -> None:
        cfg = Config(token=None)
        assert cfg.masked_token() == "(not set)"

    def test_masked_token_exactly_4_chars(self) -> None:
        cfg = Config(token="abcd")
        assert cfg.masked_token() == "****"

    def test_require_endpoint_raises_when_missing(self) -> None:
        cfg = Config(endpoint=None)
        with pytest.raises(ValueError, match="No SourceBot endpoint configured"):
            cfg.require_endpoint()

    def test_require_endpoint_returns_value(self) -> None:
        cfg = Config(endpoint="https://sb.example.com")
        assert cfg.require_endpoint() == "https://sb.example.com"

    def test_require_token_raises_when_missing(self) -> None:
        cfg = Config(token=None)
        with pytest.raises(ValueError, match="No API token configured"):
            cfg.require_token()

    def test_require_token_returns_value(self) -> None:
        cfg = Config(token="tok-123")
        assert cfg.require_token() == "tok-123"
