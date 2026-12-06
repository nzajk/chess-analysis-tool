from __future__ import annotations

from typing import Any

import pytest


def make_raw_game(
    end_time: int,
    *,
    white: str = "me",
    black: str = "opponent",
    white_result: str = "win",
    black_result: str = "resigned",
    time_class: str = "blitz",
    rated: bool = True,
    rules: str = "chess",
) -> dict[str, Any]:
    """A minimal game dict shaped like the Chess.com archive payload."""
    return {
        "url": f"https://www.chess.com/game/live/{end_time}",
        "uuid": f"uuid-{end_time}",
        "pgn": f'[Event "Live Chess"]\n[EndTime "{end_time}"]\n\n1. e4 e5 1-0',
        "end_time": end_time,
        "time_control": "180",
        "time_class": time_class,
        "rated": rated,
        "rules": rules,
        "eco": "https://www.chess.com/openings/Kings-Pawn-Opening",
        "fen": "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 2",
        "white": {"username": white, "rating": 1500, "result": white_result},
        "black": {"username": black, "rating": 1480, "result": black_result},
    }


class FakeSource:
    """In-memory stand-in for ChessComClient."""

    def __init__(self, archives: dict[str, list[dict[str, Any]]]) -> None:
        self.archives = archives  # url -> games, insertion order = oldest first
        self.requested: list[str] = []

    def get_archive_urls(self, username: str) -> list[str]:
        return list(self.archives)

    def get_archive_games(self, archive_url: str) -> list[dict[str, Any]]:
        self.requested.append(archive_url)
        return self.archives[archive_url]


@pytest.fixture
def raw_game():
    return make_raw_game
