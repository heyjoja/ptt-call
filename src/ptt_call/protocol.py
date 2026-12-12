"""Names, close codes and the identity of one connection, shared by session and admission."""

from typing import NamedTuple

NAME = r"^[A-Za-z0-9_-]{1,32}$"
NOT_FOUND, FORBIDDEN, NAME_TAKEN = 4404, 4403, 4409  # WebSocket close codes
SLOW_CLIENT, ENDED, REPLACED, STALE_SESSION = 4408, 4410, 4411, 4412


class Member(NamedTuple):
    room: str
    user: str
    token: str | None = None  # creator token: makes this connection the main moderator
    resume: str | None = None  # session token: take over this user's place after a drop
    session: bool = False  # the client supports sessions: issue it a resume token
