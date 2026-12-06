"""Convert raw Chess.com game JSON into :class:`chess_analysis.models.Game`."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

from chess_analysis.chesscom.errors import GameParseError
from chess_analysis.models import Game, Player


def _parse_player(raw: Any, side: str) -> Player:
    if not isinstance(raw, Mapping) or "username" not in raw:
        raise GameParseError(f"Missing '{side}' player data")
    rating = raw.get("rating")
    return Player(
        username=str(raw["username"]),
        rating=int(rating) if rating is not None else None,
        result_code=str(raw.get("result", "")),
    )


def parse_game(raw: Mapping[str, Any]) -> Game:
    """Parse one game from a monthly archive.

    Raises :class:`GameParseError` if a required field is missing.
    """
    try:
        end_time = datetime.fromtimestamp(int(raw["end_time"]), tz=timezone.utc)
        url = str(raw["url"])
        pgn = str(raw["pgn"])
    except (KeyError, TypeError, ValueError) as exc:
        raise GameParseError(f"Game is missing required field: {exc}") from exc

    return Game(
        # Older games may lack a uuid; the URL is unique too.
        uuid=str(raw.get("uuid") or url),
        url=url,
        pgn=pgn,
        end_time=end_time,
        time_class=str(raw.get("time_class", "")),
        time_control=str(raw.get("time_control", "")),
        rated=bool(raw.get("rated", False)),
        rules=str(raw.get("rules", "chess")),
        white=_parse_player(raw.get("white"), "white"),
        black=_parse_player(raw.get("black"), "black"),
        initial_fen=raw.get("initial_setup") or None,
        final_fen=raw.get("fen") or None,
        eco_url=raw.get("eco") or None,
    )
