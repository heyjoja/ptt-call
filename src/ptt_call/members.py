"""Connected members of a room and message delivery to them."""

import asyncio
from collections.abc import Awaitable, Callable
from contextlib import suppress
from typing import Any

Msg = dict[str, Any]
Send = Callable[[Msg], Awaitable[None]]


class Members(dict[str, Send]):
    async def deliver(self, users: list[str], msg: Msg) -> None:
        """Send to everyone at once: a slow client must not hold up the rest (ADR 0016)."""
        sends = [self[u] for u in users if u in self]
        await asyncio.gather(*(self._one(send, msg) for send in sends))

    @staticmethod
    async def _one(send: Send, msg: Msg) -> None:
        with suppress(Exception):  # dead socket; its handler calls leave()
            await send(msg)
