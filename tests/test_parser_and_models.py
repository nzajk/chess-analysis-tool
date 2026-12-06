import pytest

from chess_analysis.chesscom import GameParseError, parse_game
from chess_analysis.models import Color, Outcome, outcome_from_result_code


def test_parse_game_maps_fields(raw_game):
    game = parse_game(raw_game(1_700_000_000))

    assert game.uuid == "uuid-1700000000"
    assert game.end_time.year == 2023
    assert game.white.username == "me"
    assert game.white.rating == 1500
    assert game.time_class == "blitz"
    assert game.rated is True
    assert game.opening_name == "Kings Pawn Opening"


def test_parse_game_requires_pgn(raw_game):
    raw = raw_game(1)
    del raw["pgn"]
    with pytest.raises(GameParseError):
        parse_game(raw)


def test_parse_game_falls_back_to_url_for_uuid(raw_game):
    raw = raw_game(1)
    del raw["uuid"]
    assert parse_game(raw).uuid == raw["url"]


def test_color_and_outcome_are_case_insensitive(raw_game):
    game = parse_game(raw_game(1, white="Opp", black="Me", white_result="checkmated",
                               black_result="win"))
    assert game.color_of("me") is Color.BLACK
    assert game.outcome_for("ME") is Outcome.WIN
    assert game.outcome_for("opp") is Outcome.LOSS


def test_color_of_unknown_player_raises(raw_game):
    with pytest.raises(ValueError):
        parse_game(raw_game(1)).color_of("someone-else")


@pytest.mark.parametrize(
    "code, expected",
    [
        ("win", Outcome.WIN),
        ("agreed", Outcome.DRAW),
        ("stalemate", Outcome.DRAW),
        ("timevsinsufficient", Outcome.DRAW),
        ("resigned", Outcome.LOSS),
        ("timeout", Outcome.LOSS),
        ("abandoned", Outcome.LOSS),
    ],
)
def test_outcome_from_result_code(code, expected):
    assert outcome_from_result_code(code) is expected
