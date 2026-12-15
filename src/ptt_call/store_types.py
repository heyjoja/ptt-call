"""What a meeting writes to disk and reads back (ADR 0030). The room only knows this contract."""

import hashlib
from collections.abc import Mapping
from typing import NamedTuple, Protocol

from ptt_call.floor import Event


def digest(token: str) -> str:
    """Tokens are stored only as this hash: the folder holds no secret that could be replayed."""
    return hashlib.sha256(token.encode()).hexdigest()


class Limits(NamedTuple):
    turn: float
    claim: float


class About(NamedTuple):
    """What the meeting is about: an optional title and an optional agenda (ADR 0080)."""

    title: str = ""
    agenda: tuple[str, ...] = ()


class NewMeeting(NamedTuple):
    code: str
    limits: Limits
    creator_hash: str
    about: About = About()


class Saved(NamedTuple):
    """The parts of a room that change while it runs and must survive a restart."""

    duplex: bool
    ended: bool
    hands: tuple[str, ...]
    board: bool = False  # the whiteboard is shown (ADR 0047)


class Person(NamedTuple):
    user: str
    role: str  # main | moderator | participant
    connected: bool  # in the room when it was last saved


class Restored(NamedTuple):
    limits: Limits
    creator_hash: str
    saved: Saved
    people: tuple[Person, ...]
    age: float = 0.0  # seconds since the meeting was created (ADR 0059)
    about: About = About()


class Store(Protocol):
    def record(
        self, events: list[Event], saved: Saved, roles: Mapping[str, str]
    ) -> None: ...

    def set_session(self, user: str, token_hash: str) -> None: ...

    def user_for(self, token_hash: str) -> str | None: ...

    def role_of(self, user: str) -> str: ...

    def people(self) -> tuple[Person, ...]: ...

    def close(self) -> None: ...
