import pytest
import requests

from chess_analysis.chesscom import ChessComClient, ChessComError, PlayerNotFoundError


class FakeResponse:
    def __init__(self, status_code=200, payload=None, headers=None):
        self.status_code = status_code
        self._payload = payload or {}
        self.headers = headers or {}

    @property
    def ok(self):
        return self.status_code < 400

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.headers = {}
        self.urls = []

    def get(self, url, timeout):
        self.urls.append(url)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    def close(self):
        pass


def make_client(responses, max_retries=2):
    session = FakeSession(responses)
    sleeps = []
    client = ChessComClient(
        user_agent="test-agent",
        max_retries=max_retries,
        session=session,
        sleep=sleeps.append,
    )
    return client, session, sleeps


def test_sets_user_agent_and_lowercases_username():
    client, session, _ = make_client([FakeResponse(payload={"archives": ["a", "b"]})])

    assert client.get_archive_urls("MagnusCarlsen") == ["a", "b"]
    assert session.headers["User-Agent"] == "test-agent"
    assert session.urls[0].endswith("/player/magnuscarlsen/games/archives")


def test_unknown_player_raises_player_not_found():
    client, _, _ = make_client([FakeResponse(status_code=404)])
    with pytest.raises(PlayerNotFoundError):
        client.get_archive_urls("nobody")


def test_retries_rate_limit_honouring_retry_after():
    client, _, sleeps = make_client(
        [
            FakeResponse(status_code=429, headers={"Retry-After": "5"}),
            FakeResponse(payload={"games": [{"id": 1}]}),
        ]
    )

    assert client.get_archive_games("url") == [{"id": 1}]
    assert sleeps == [5.0]


def test_retries_network_errors_then_gives_up():
    client, _, sleeps = make_client(
        [requests.ConnectionError("boom")] * 3, max_retries=2
    )
    with pytest.raises(ChessComError):
        client.get_archive_games("url")
    assert sleeps == [1.0, 2.0]


def test_non_retryable_error_raises_immediately():
    client, _, sleeps = make_client([FakeResponse(status_code=403)])
    with pytest.raises(ChessComError):
        client.get_archive_games("url")
    assert sleeps == []
