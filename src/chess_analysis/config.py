"""Application configuration.

Settings are read from a JSON file (``config.json`` by default; see
``config.example.json``). Every section is optional and falls back to
defaults, so a minimal config only needs a username. Secrets can also be
supplied through environment variables, which take precedence over the file:

* ``CHESS_ANALYSIS_CONFIG``      path to the config file
* ``CHESS_ANALYSIS_LLM_API_KEY`` LLM API key
* ``CHESS_ANALYSIS_USERNAME``    Chess.com username
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, fields, replace
from pathlib import Path
from typing import Any, Mapping

DEFAULT_CONFIG_PATH = Path("config.json")

ENV_CONFIG_PATH = "CHESS_ANALYSIS_CONFIG"
ENV_LLM_API_KEY = "CHESS_ANALYSIS_LLM_API_KEY"
ENV_USERNAME = "CHESS_ANALYSIS_USERNAME"

VALID_TIME_CLASSES = frozenset({"bullet", "blitz", "rapid", "daily"})


class ConfigError(ValueError):
    """Raised when the configuration file is missing values or malformed."""


@dataclass(frozen=True)
class ChessComConfig:
    username: str = ""
    user_agent: str = "chess-analysis/0.1"
    timeout_seconds: float = 15.0
    max_retries: int = 3


@dataclass(frozen=True)
class FetchConfig:
    game_count: int = 50
    time_classes: tuple[str, ...] = ()  # empty = all time classes
    rated_only: bool = False
    standard_only: bool = True  # skip variants such as chess960

    def __post_init__(self) -> None:
        if self.game_count < 1:
            raise ConfigError("fetch.game_count must be at least 1")
        unknown = set(self.time_classes) - VALID_TIME_CLASSES
        if unknown:
            raise ConfigError(
                f"fetch.time_classes has unknown values {sorted(unknown)}; "
                f"expected any of {sorted(VALID_TIME_CLASSES)}"
            )


@dataclass(frozen=True)
class LLMConfig:
    provider: str = "anthropic"
    api_key: str = field(default="", repr=False)  # never print the key
    model: str = "claude-sonnet-5-5"


@dataclass(frozen=True)
class EngineConfig:
    stockfish_path: str = "stockfish"
    depth: int = 18
    threads: int = 2
    hash_mb: int = 256


@dataclass(frozen=True)
class StorageConfig:
    database_path: str = "data/chess_analysis.db"


@dataclass(frozen=True)
class AppConfig:
    chesscom: ChessComConfig = field(default_factory=ChessComConfig)
    fetch: FetchConfig = field(default_factory=FetchConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    engine: EngineConfig = field(default_factory=EngineConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)


_SECTIONS: dict[str, type] = {
    "chesscom": ChessComConfig,
    "fetch": FetchConfig,
    "llm": LLMConfig,
    "engine": EngineConfig,
    "storage": StorageConfig,
}


def _build_section(cls: type, name: str, raw: Any) -> Any:
    if raw is None:
        return cls()
    if not isinstance(raw, Mapping):
        raise ConfigError(f"'{name}' must be an object")
    known = {f.name for f in fields(cls)}
    unknown = set(raw) - known
    if unknown:
        raise ConfigError(f"Unknown keys in '{name}': {sorted(unknown)}")
    values = dict(raw)
    # JSON has no tuples; normalise list fields so dataclasses stay hashable.
    for key, value in values.items():
        if isinstance(value, list):
            values[key] = tuple(value)
    try:
        return cls(**values)
    except TypeError as exc:
        raise ConfigError(f"Invalid '{name}' section: {exc}") from exc


def config_from_dict(data: Mapping[str, Any]) -> AppConfig:
    """Build an :class:`AppConfig` from an already-parsed mapping."""
    unknown = set(data) - set(_SECTIONS)
    if unknown:
        raise ConfigError(f"Unknown config sections: {sorted(unknown)}")
    return AppConfig(
        **{name: _build_section(cls, name, data.get(name)) for name, cls in _SECTIONS.items()}
    )


def _apply_env_overrides(config: AppConfig, env: Mapping[str, str]) -> AppConfig:
    if env.get(ENV_LLM_API_KEY):
        config = replace(config, llm=replace(config.llm, api_key=env[ENV_LLM_API_KEY]))
    if env.get(ENV_USERNAME):
        config = replace(
            config, chesscom=replace(config.chesscom, username=env[ENV_USERNAME])
        )
    return config


def load_config(
    path: str | os.PathLike[str] | None = None,
    env: Mapping[str, str] | None = None,
) -> AppConfig:
    """Load configuration from ``path`` (or the default location).

    A missing file at the *default* location is not an error: defaults plus
    environment overrides are used. A missing file at an explicitly given
    path is an error.
    """
    env = os.environ if env is None else env
    explicit = path is not None or bool(env.get(ENV_CONFIG_PATH))
    config_path = Path(path or env.get(ENV_CONFIG_PATH) or DEFAULT_CONFIG_PATH)

    if config_path.exists():
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigError(f"{config_path} is not valid JSON: {exc}") from exc
        if not isinstance(data, Mapping):
            raise ConfigError(f"{config_path} must contain a JSON object")
        config = config_from_dict(data)
    elif explicit:
        raise ConfigError(f"Config file not found: {config_path}")
    else:
        config = AppConfig()

    return _apply_env_overrides(config, env)
