"""Command-line entry point: ``chess-analysis <command> ...``."""

from __future__ import annotations

import argparse
import logging
import sys
from typing import Sequence

from chess_analysis.chesscom import ChessComClient, ChessComError
from chess_analysis.config import VALID_TIME_CLASSES, AppConfig, ConfigError, load_config
from chess_analysis.export import export_games
from chess_analysis.models import Game
from chess_analysis.services import GameFetcher, GameFilter


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="chess-analysis", description="Analyze your Chess.com games."
    )
    parser.add_argument("--config", help="Path to config JSON (default: config.json)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show debug logs")
    commands = parser.add_subparsers(dest="command", required=True)

    fetch = commands.add_parser("fetch", help="Fetch your most recent games")
    fetch.add_argument("username", nargs="?", help="Chess.com username (default: config)")
    fetch.add_argument("-n", "--count", type=int, help="Number of games to fetch")
    fetch.add_argument(
        "-t",
        "--time-class",
        dest="time_classes",
        action="append",
        choices=sorted(VALID_TIME_CLASSES),
        help="Only this time class (repeatable)",
    )
    rated = fetch.add_mutually_exclusive_group()
    rated.add_argument("--rated-only", dest="rated_only", action="store_true", default=None)
    rated.add_argument("--include-unrated", dest="rated_only", action="store_false")
    fetch.add_argument("-o", "--output", help="Save games to a .pgn or .json file")
    fetch.set_defaults(handler=run_fetch)

    return parser


def run_fetch(args: argparse.Namespace, config: AppConfig) -> int:
    username = args.username or config.chesscom.username
    if not username:
        print("error: no username given and none set in config", file=sys.stderr)
        return 2

    count = args.count or config.fetch.game_count
    game_filter = GameFilter(
        time_classes=frozenset(args.time_classes or config.fetch.time_classes),
        rated_only=config.fetch.rated_only if args.rated_only is None else args.rated_only,
        standard_only=config.fetch.standard_only,
    )

    with ChessComClient(
        user_agent=config.chesscom.user_agent,
        timeout_seconds=config.chesscom.timeout_seconds,
        max_retries=config.chesscom.max_retries,
    ) as client:
        games = GameFetcher(client).fetch_recent_games(username, count, game_filter)

    print_games(games, username)
    if args.output:
        path = export_games(games, args.output)
        print(f"\nSaved {len(games)} games to {path}")
    return 0


def print_games(games: Sequence[Game], username: str) -> None:
    if not games:
        print(f"No games found for {username} with the current filters.")
        return
    print(f"{len(games)} most recent games for {username}:\n")
    for game in games:
        color = game.color_of(username)
        opponent = game.player(color.opposite)
        rating = opponent.rating if opponent.rating is not None else "?"
        print(
            f"{game.end_time:%Y-%m-%d}  {color.value:<5}  "
            f"{game.outcome_for(username).value:<4}  {game.time_class:<6}  "
            f"vs {opponent.username} ({rating})  {game.url}"
        )


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )
    try:
        config = load_config(args.config)
        return args.handler(args, config)
    except (ConfigError, ChessComError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
