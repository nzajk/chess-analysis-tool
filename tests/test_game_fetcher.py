import pytest

from chess_analysis.services import GameFetcher, GameFilter

from conftest import FakeSource, make_raw_game

JAN = "https://api.chess.com/pub/player/me/games/2026/01"
FEB = "https://api.chess.com/pub/player/me/games/2026/02"
MAR = "https://api.chess.com/pub/player/me/games/2026/03"


def test_returns_newest_games_first_and_stops_early():
    source = FakeSource(
        {
            JAN: [make_raw_game(100), make_raw_game(110)],
            FEB: [make_raw_game(210), make_raw_game(200)],
            MAR: [make_raw_game(300)],
        }
    )

    games = GameFetcher(source).fetch_recent_games("me", 3)

    assert [g.end_time.timestamp() for g in games] == [300, 210, 200]
    assert source.requested == [MAR, FEB]  # January never downloaded


def test_returns_fewer_when_history_is_short():
    source = FakeSource({JAN: [make_raw_game(1)]})
    assert len(GameFetcher(source).fetch_recent_games("me", 10)) == 1


def test_filters_are_applied_before_counting():
    source = FakeSource(
        {
            JAN: [make_raw_game(1, time_class="rapid")],
            FEB: [
                make_raw_game(2, time_class="bullet"),
                make_raw_game(3, rated=False),
                make_raw_game(4, rules="chess960"),
                make_raw_game(5),
            ],
        }
    )
    game_filter = GameFilter(
        time_classes=frozenset({"blitz", "rapid"}), rated_only=True, standard_only=True
    )

    games = GameFetcher(source).fetch_recent_games("me", 5, game_filter)

    assert [g.end_time.timestamp() for g in games] == [5, 1]


def test_unparseable_games_are_skipped():
    broken = make_raw_game(2)
    del broken["white"]
    source = FakeSource({JAN: [make_raw_game(1), broken]})

    games = GameFetcher(source).fetch_recent_games("me", 5)

    assert len(games) == 1


def test_count_must_be_positive():
    with pytest.raises(ValueError):
        GameFetcher(FakeSource({})).fetch_recent_games("me", 0)
