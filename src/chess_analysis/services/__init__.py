"""Pipeline steps, each independent of how it is invoked (CLI, tests, ...)."""

from chess_analysis.services.game_fetcher import GameFetcher, GameFilter

__all__ = ["GameFetcher", "GameFilter"]
