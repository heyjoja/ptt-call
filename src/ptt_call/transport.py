"""Sending to one WebSocket: bounded, and a client that cannot keep up is disconnected (ADR 0016)."""

import asyncio
from contextlib import suppress

from fastapi import WebSocket

from ptt_call.members import Msg
from ptt_call.protocol import ENDED, SLOW_CLIENT

SEND_TIMEOUT = 2.0  # a client that cannot take a message in this long is too slow


class Connection:
    """One client's socket. Callable like a `Send`; closed after `ended` or when it stops keeping up."""

    def __init__(self, ws: WebSocket) -> None:
        self._ws, self._dropped = ws, False

    async def __call__(self, msg: Msg) -> None:
        if self._dropped:
            return
        try:
            async with asyncio.timeout(SEND_TIMEOUT):
                await self._ws.send_json(msg)
                if msg["type"] == "ended":
                    await self._ws.close(code=ENDED)
        except TimeoutError:
            self._dropped = True
            await self.close(SLOW_CLIENT)

    async def close(self, code: int) -> None:
        with suppress(Exception):
            async with asyncio.timeout(SEND_TIMEOUT):
                await self._ws.close(code=code)


def sender(ws: WebSocket) -> Connection:
    return Connection(ws)
