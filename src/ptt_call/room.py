"""One call room: a Floor plus the connected members. Transport-agnostic."""

from collections.abc import Awaitable, Callable
from contextlib import suppress
from typing import Any

from ptt_call.floor import Event, Floor

Msg = dict[str, Any]
Send = Callable[[Msg], Awaitable[None]]


class Room:
    def __init__(
        self, turn_limit: float, claim_limit: float = 7.0, beat_limit: float = 3.0
    ) -> None:
        self.floor = Floor(turn_limit, claim_limit, beat_limit)
        self.members: dict[str, Send] = {}
        self._actions = {
            "take": self.floor.take,
            "release": self.floor.release,
            "queue": self.floor.enqueue,
            "cancel": self.floor.leave,
            "beat": self.floor.beat,
        }

    async def join(self, user: str, send: Send, now: float) -> None:
        if user in self.members:
            raise ValueError("name already taken in this room")
        self.members[user] = send
        await self._broadcast([("joined", user)], now)

    async def leave(self, user: str, now: float) -> None:
        self.members.pop(user, None)
        await self._broadcast([("left", user), *self.floor.leave(user, now)], now)

    async def handle(self, user: str, action: str, now: float) -> None:
        await self._broadcast(self._actions[action](user, now), now)

    async def tick(self, now: float) -> None:
        await self._broadcast(self.floor.tick(now), now)

    def _snapshot(self, now: float) -> Msg:
        return {
            "holder": self.floor.holder,
            "pending": self.floor.pending,
            "queue": list(self.floor.queue),
            "remaining": self.floor.remaining(now),
            "members": sorted(self.members),
        }

    async def _broadcast(self, events: list[Event], now: float) -> None:
        for name, user in events:
            msg = {"type": name, "user": user, **self._snapshot(now)}
            targets = [user] if name == "denied" else list(self.members)
            await self._send_to(targets, msg)

    async def _send_to(self, users: list[str], msg: Msg) -> None:
        sends = [self.members[u] for u in users if u in self.members]
        for send in sends:
            with suppress(Exception):  # dead socket; its handler calls leave()
                await send(msg)
