"""Step 1 of the pipeline: fetch a user's most recent games."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Iterable, Iterator, Protocol

from chess_analysis.chesscom.errors import GameParseError
from chess_analysis.chesscom.parser import parse_game
from chess_analysis.config import FetchConfig
from chess_analysis.models import Game

log = logging.getLogger(__name__)


class GameSource(Protocol):
    """What the fetcher needs from an API client (eases testing)."""

    def get_archive_urls(self, username: str) -> list[str]: ...

    def get_archive_games(self, archive_url: str) -> list[dict]: ...


@dataclass(frozen=True)
class GameFilter:
    time_classes: frozenset[str] = frozenset()  # empty = accept all
    rated_only: bool = False
    standard_only: bool = True

    @classmethod
    def from_config(cls, config: FetchConfig) -> "GameFilter":
        return cls(
            time_classes=frozenset(config.time_classes),
            rated_only=config.rated_only,
            standard_only=config.standard_only,
        )

    def matches(self, game: Game) -> bool:
        if self.time_classes and game.time_class not in self.time_classes:
            return False
        if self.rated_only and not game.rated:
            return False
        if self.standard_only and game.rules != "chess":
            return False
        return True


class GameFetcher:
    def __init__(self, source: GameSource) -> None:
        self._source = source

    def fetch_recent_games(
        self,
        username: str,
        count: int,
        game_filter: GameFilter | None = None,
    ) -> list[Game]:
        """Return up to ``count`` games, newest first, that pass ``game_filter``.

        Archives are read newest-month first and reading stops as soon as
        enough games have been collected, so only the months needed are
        downloaded.
        """
        if count < 1:
            raise ValueError("count must be at least 1")
        game_filter = game_filter or GameFilter()

        games: list[Game] = []
        for archive_url in reversed(self._source.get_archive_urls(username)):
            log.info("Reading archive %s", archive_url)
            monthly = self._parse_all(self._source.get_archive_games(archive_url))
            for game in sorted(monthly, key=lambda g: g.end_time, reverse=True):
                if game_filter.matches(game):
                    games.append(game)
                    if len(games) == count:
                        return games
        return games

    @staticmethod
    def _parse_all(raw_games: Iterable[dict]) -> Iterator[Game]:
        for raw in raw_games:
            try:
                yield parse_game(raw)
            except GameParseError as exc:
                log.warning("Skipping unparseable game %s: %s", raw.get("url"), exc)
