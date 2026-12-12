"""Names, close codes and the identity of one connection, shared by session and admission."""

import unicodedata
from typing import NamedTuple

NAME = r"^[A-Za-z0-9_-]{1,32}$"  # machine-made values: meeting codes and tokens
NAME_LIMIT = 32
INVALID_NAME, NOT_FOUND, FORBIDDEN, NAME_TAKEN = (
    4400,
    4404,
    4403,
    4409,
)  # WebSocket close codes
SLOW_CLIENT, ENDED, REPLACED, STALE_SESSION = 4408, 4410, 4411, 4412
_PUNCTUATION = (
    " ._'-\u2019"  # a person's name may use these besides letters and numbers
)


def clean_name(raw: str) -> str:
    """Tidy what a person typed: compose accents (NFC) and trim the edges."""
    return unicodedata.normalize("NFC", raw).strip()


def valid_name(name: str) -> bool:
    """A display name (ADR 0018): letters, numbers and marks of any script plus a few signs.

    It must start with a letter or number, have no control or invisible characters, and fit in 32.
    """
    if not 1 <= len(name) <= NAME_LIMIT or name != name.strip():
        return False
    kinds = [unicodedata.category(c)[0] for c in name]
    return kinds[0] in "LN" and all(
        k in "LNM" or c in _PUNCTUATION for k, c in zip(kinds, name, strict=True)
    )


class Member(NamedTuple):
    room: str
    user: str
    token: str | None = None  # creator token: makes this connection the main moderator
    resume: str | None = None  # session token: take over this user's place after a drop
    session: bool = False  # the client supports sessions: issue it a resume token
