"""Sessions: a dropped member keeps their place for a grace period and can resume (ADR 0017)."""

import secrets
from collections.abc import Iterable
from typing import TYPE_CHECKING

from ptt_call.members import Msg, Send
from ptt_call.store_types import Person, digest

if TYPE_CHECKING:
    from ptt_call.room import Room


async def _gone(msg: Msg) -> None:
    """Stand-in connection for a member who is reconnecting: messages to them are dropped."""
    return


class Sessions:
    def __init__(self, room: "Room") -> None:
        self.room = room
        self._tokens: dict[str, str] = {}  # resume token -> user
        self._deadline: dict[
            str, float
        ] = {}  # user -> when their reconnect window ends

    def issue(self, user: str) -> str:
        token = secrets.token_urlsafe(16)
        self._tokens[token] = user
        self.room.store.set_session(user, digest(token))
        return token

    def user_for(self, token: str) -> str | None:
        return self._tokens.get(token) or self.room.store.user_for(digest(token))

    def adopt(self, people: Iterable[Person], now: float) -> None:
        """A meeting came back from disk: those who were in it are reconnecting, with their roles waiting."""
        for person in people:
            if person.connected:
                self.room.members[person.user] = _gone
                self._deadline[person.user] = now + self.room.grace
                self.room.roles.restore(person.user, person.role)

    async def detach(self, user: str, send: Send, now: float) -> None:
        """The connection dropped: keep the member, role and queue place, but stop sending to them."""
        if self.room.members.get(user) is not send:
            return  # a newer connection already took this place over
        self.room.members[user] = _gone
        self._deadline[user] = now + self.room.grace

    async def resume(self, user: str, send: Send, now: float) -> Send | None:
        """Hand the place to a new connection. Returns the previous one so a live one can be closed."""
        old = self.room.members.get(user)
        self.room.members[user] = send
        self._deadline.pop(user, None)
        await self.room.broadcast([("resumed", user)], now)
        return old

    async def expire(self, now: float) -> None:
        for user, deadline in list(self._deadline.items()):
            if now >= deadline:
                await self.room.leave(user, now)

    def forget(self, user: str) -> None:
        self._deadline.pop(user, None)
        for token in [t for t, u in self._tokens.items() if u == user]:
            del self._tokens[token]
