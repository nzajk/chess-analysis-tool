"""Write fetched games to disk (PGN or JSON) until SQLite storage lands."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, Sequence

from chess_analysis.models import Game


def game_to_dict(game: Game) -> dict[str, Any]:
    data = asdict(game)
    data["end_time"] = game.end_time.isoformat()
    return data


def write_pgn(games: Sequence[Game], path: Path) -> None:
    path.write_text("\n\n".join(g.pgn.strip() for g in games) + "\n", encoding="utf-8")


def write_json(games: Sequence[Game], path: Path) -> None:
    payload = [game_to_dict(g) for g in games]
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


_WRITERS = {".pgn": write_pgn, ".json": write_json}


def export_games(games: Sequence[Game], path: str | Path) -> Path:
    """Write ``games`` to ``path``; the format is chosen by file extension."""
    path = Path(path)
    writer = _WRITERS.get(path.suffix.lower())
    if writer is None:
        raise ValueError(
            f"Unsupported export format '{path.suffix}'; use one of {sorted(_WRITERS)}"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    writer(games, path)
    return path
