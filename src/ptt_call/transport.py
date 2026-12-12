"""Sending to one WebSocket: bounded, and a client that cannot keep up is disconnected (ADR 0016)."""

import asyncio
from contextlib import suppress

from fastapi import WebSocket

from ptt_call.members import Msg, Send

SEND_TIMEOUT = 2.0  # a client that cannot take a message in this long is too slow
SLOW_CLIENT, ENDED = 4408, 4410  # WebSocket close codes


def sender(ws: WebSocket) -> Send:
    """Deliver messages to this socket. Close it after `ended`, or when it stops keeping up."""
    dropped = False

    async def send(msg: Msg) -> None:
        nonlocal dropped
        if dropped:
            return
        try:
            async with asyncio.timeout(SEND_TIMEOUT):
                await ws.send_json(msg)
                if msg["type"] == "ended":
                    await ws.close(code=ENDED)
        except TimeoutError:
            dropped = True
            await _close(ws, SLOW_CLIENT)

    return send


async def _close(ws: WebSocket, code: int) -> None:
    with suppress(Exception):
        async with asyncio.timeout(SEND_TIMEOUT):
            await ws.close(code=code)
