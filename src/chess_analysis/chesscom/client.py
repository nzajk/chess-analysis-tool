"""Thin HTTP client for the Chess.com Published-Data API.

Docs: https://www.chess.com/news/view/published-data-api

The API is public and read-only. Chess.com asks clients to send a
descriptive User-Agent (ideally with contact info) and to make requests
serially; parallel requests may be rate-limited with HTTP 429.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Callable

import requests

from chess_analysis.chesscom.errors import ChessComError, PlayerNotFoundError

log = logging.getLogger(__name__)

BASE_URL = "https://api.chess.com/pub"
_RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})


class ChessComClient:
    def __init__(
        self,
        user_agent: str,
        timeout_seconds: float = 15.0,
        max_retries: int = 3,
        backoff_seconds: float = 1.0,
        session: requests.Session | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._session = session or requests.Session()
        self._session.headers.update(
            {"User-Agent": user_agent, "Accept": "application/json"}
        )
        self._timeout = timeout_seconds
        self._max_retries = max_retries
        self._backoff = backoff_seconds
        self._sleep = sleep

    # -- public API -------------------------------------------------------

    def get_archive_urls(self, username: str) -> list[str]:
        """Monthly archive URLs for ``username``, oldest first."""
        url = f"{BASE_URL}/player/{username.lower()}/games/archives"
        data = self._get_json(url, username=username)
        return list(data.get("archives", []))

    def get_archive_games(self, archive_url: str) -> list[dict[str, Any]]:
        """Raw game dicts from one monthly archive."""
        data = self._get_json(archive_url)
        return list(data.get("games", []))

    def close(self) -> None:
        self._session.close()

    def __enter__(self) -> "ChessComClient":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    # -- internals --------------------------------------------------------

    def _get_json(self, url: str, username: str | None = None) -> dict[str, Any]:
        attempt = 0
        while True:
            try:
                response = self._session.get(url, timeout=self._timeout)
            except requests.RequestException as exc:
                if attempt >= self._max_retries:
                    raise ChessComError(f"Request to {url} failed: {exc}") from exc
                self._wait_before_retry(attempt, url, reason=str(exc))
                attempt += 1
                continue

            if response.status_code == 404 and username is not None:
                raise PlayerNotFoundError(f"Chess.com user '{username}' not found")

            if response.status_code in _RETRYABLE_STATUS and attempt < self._max_retries:
                self._wait_before_retry(
                    attempt,
                    url,
                    reason=f"HTTP {response.status_code}",
                    retry_after=response.headers.get("Retry-After"),
                )
                attempt += 1
                continue

            if not response.ok:
                raise ChessComError(
                    f"Chess.com returned HTTP {response.status_code} for {url}"
                )

            try:
                return response.json()
            except ValueError as exc:
                raise ChessComError(f"Invalid JSON from {url}") from exc

    def _wait_before_retry(
        self, attempt: int, url: str, reason: str, retry_after: str | None = None
    ) -> None:
        delay = self._backoff * (2**attempt)
        if retry_after and retry_after.isdigit():
            delay = max(delay, float(retry_after))
        log.warning("Retrying %s in %.1fs (%s)", url, delay, reason)
        self._sleep(delay)
