"""The WebSocket sender: slow clients are disconnected instead of stalling the room (ADR 0016)."""

import asyncio
import time
from typing import Any

import pytest

from ptt_call import transport
from ptt_call.protocol import SLOW_CLIENT
from ptt_call.transport import sender


class FakeWS:
    def __init__(self, *, hang_send: bool = False, hang_close: bool = False) -> None:
        self.sent: list[dict[str, Any]] = []
        self.closed: list[int] = []
        self.hang_send, self.hang_close = hang_send, hang_close

    async def send_json(self, msg: dict[str, Any]) -> None:
        if self.hang_send:
            await asyncio.sleep(3600)
        self.sent.append(msg)

    async def close(self, code: int) -> None:
        if self.hang_close:
            await asyncio.sleep(3600)
        self.closed.append(code)


@pytest.fixture(autouse=True)
def fast_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(transport, "SEND_TIMEOUT", 0.05)


def test_messages_reach_a_healthy_client() -> None:
    ws = FakeWS()
    asyncio.run(sender(ws)({"type": "granted"}))  # type: ignore[arg-type]
    assert ws.sent == [{"type": "granted"}] and ws.closed == []


def test_a_client_that_does_not_read_is_disconnected() -> None:
    ws = FakeWS(hang_send=True)
    send = sender(ws)  # type: ignore[arg-type]

    async def scenario() -> None:
        await send({"type": "a"})
        await send({"type": "b"})  # already dropped: no second attempt, no second close

    asyncio.run(scenario())
    assert ws.closed == [SLOW_CLIENT]


def test_even_a_close_that_hangs_cannot_stall_the_room() -> None:
    ws = FakeWS(hang_send=True, hang_close=True)
    started = time.monotonic()
    asyncio.run(sender(ws)({"type": "a"}))  # type: ignore[arg-type]
    assert time.monotonic() - started < 1.0


def test_the_connection_is_closed_after_the_ended_announcement() -> None:
    ws = FakeWS()
    asyncio.run(sender(ws)({"type": "ended"}))  # type: ignore[arg-type]
    assert ws.sent == [{"type": "ended"}] and ws.closed == [4410]


def test_a_connection_can_be_closed_with_a_code_and_a_stuck_close_is_bounded() -> None:
    ws = FakeWS()
    asyncio.run(sender(ws).close(4411))  # type: ignore[arg-type]
    assert ws.closed == [4411]
    stuck = FakeWS(hang_close=True)
    started = time.monotonic()
    asyncio.run(sender(stuck).close(4411))  # type: ignore[arg-type]
    assert time.monotonic() - started < 1.0
