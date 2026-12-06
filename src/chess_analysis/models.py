"""Domain models shared across the pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Color(str, Enum):
    WHITE = "white"
    BLACK = "black"

    @property
    def opposite(self) -> "Color":
        return Color.BLACK if self is Color.WHITE else Color.WHITE


class Outcome(str, Enum):
    WIN = "win"
    LOSS = "loss"
    DRAW = "draw"


# Chess.com per-player result codes that mean the game was drawn.
_DRAW_CODES = frozenset(
    {"agreed", "repetition", "stalemate", "insufficient", "50move", "timevsinsufficient"}
)


def outcome_from_result_code(code: str) -> Outcome:
    """Map a Chess.com player result code (e.g. ``"resigned"``) to an outcome."""
    if code == "win":
        return Outcome.WIN
    if code in _DRAW_CODES:
        return Outcome.DRAW
    return Outcome.LOSS


@dataclass(frozen=True)
class Player:
    username: str
    rating: int | None
    result_code: str

    @property
    def outcome(self) -> Outcome:
        return outcome_from_result_code(self.result_code)


@dataclass(frozen=True)
class Game:
    """A single finished game as fetched from Chess.com."""

    uuid: str
    url: str
    pgn: str
    end_time: datetime
    time_class: str
    time_control: str
    rated: bool
    rules: str
    white: Player
    black: Player
    initial_fen: str | None = None
    final_fen: str | None = None
    eco_url: str | None = None

    def color_of(self, username: str) -> Color:
        """Return which side ``username`` played (case-insensitive)."""
        name = username.casefold()
        if self.white.username.casefold() == name:
            return Color.WHITE
        if self.black.username.casefold() == name:
            return Color.BLACK
        raise ValueError(f"{username!r} did not play in game {self.uuid}")

    def player(self, color: Color) -> Player:
        return self.white if color is Color.WHITE else self.black

    def outcome_for(self, username: str) -> Outcome:
        return self.player(self.color_of(username)).outcome

    @property
    def opening_name(self) -> str | None:
        """Readable opening name derived from the ECO URL, if present."""
        if not self.eco_url:
            return None
        slug = self.eco_url.rstrip("/").rsplit("/", 1)[-1]
        return slug.replace("-", " ") or None
