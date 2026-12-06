"""Errors raised by the Chess.com integration."""


class ChessComError(RuntimeError):
    """Any failure talking to or understanding the Chess.com API."""


class PlayerNotFoundError(ChessComError):
    """The requested username does not exist on Chess.com."""


class GameParseError(ChessComError):
    """A game payload is missing fields we rely on."""
