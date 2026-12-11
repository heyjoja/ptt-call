"""Connected members of a room and message delivery to them."""

from collections.abc import Awaitable, Callable
from contextlib import suppress
from typing import Any

Msg = dict[str, Any]
Send = Callable[[Msg], Awaitable[None]]


class Members(dict[str, Send]):
    async def deliver(self, users: list[str], msg: Msg) -> None:
        sends = [self[u] for u in users if u in self]
        for send in sends:
            with suppress(Exception):  # dead socket; its handler calls leave()
                await send(msg)
