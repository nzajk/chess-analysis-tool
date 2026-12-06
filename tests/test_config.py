import json
from pathlib import Path

import pytest

from chess_analysis.config import (
    ENV_LLM_API_KEY,
    ConfigError,
    config_from_dict,
    load_config,
)

EXAMPLE_CONFIG = Path(__file__).resolve().parents[1] / "config.example.json"


def write(tmp_path, data):
    path = tmp_path / "config.json"
    path.write_text(json.dumps(data))
    return path


def test_example_config_is_valid():
    config = load_config(EXAMPLE_CONFIG, env={})
    assert config.fetch.time_classes == ("rapid", "blitz")
    assert config.llm.provider == "anthropic"


def test_missing_sections_use_defaults(tmp_path):
    config = load_config(write(tmp_path, {"chesscom": {"username": "me"}}), env={})
    assert config.chesscom.username == "me"
    assert config.fetch.game_count == 50


def test_env_overrides_api_key_and_key_is_not_printed(tmp_path):
    path = write(tmp_path, {"llm": {"api_key": "from-file"}})
    config = load_config(path, env={ENV_LLM_API_KEY: "sk-secret"})
    assert config.llm.api_key == "sk-secret"
    assert "sk-secret" not in repr(config)


def test_missing_default_file_is_fine(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert load_config(env={}).chesscom.username == ""


def test_missing_explicit_file_is_an_error(tmp_path):
    with pytest.raises(ConfigError):
        load_config(tmp_path / "nope.json", env={})


@pytest.mark.parametrize(
    "data",
    [
        {"unknown_section": {}},
        {"fetch": {"typo_key": 1}},
        {"fetch": {"time_classes": ["hyperbullet"]}},
        {"fetch": {"game_count": 0}},
        {"llm": "not-an-object"},
    ],
)
def test_invalid_config_is_rejected(data):
    with pytest.raises(ConfigError):
        config_from_dict(data)
