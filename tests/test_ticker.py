import asyncio
import time
from contextlib import suppress
from typing import Any

from ptt_call.hub import Hub
from ptt_call.server import _ticker


def test_ticker_expires_turns_in_real_time() -> None:
    seen: list[dict[str, Any]] = []

    async def send(msg: dict[str, Any]) -> None:
        seen.append(msg)

    async def scenario() -> None:
        hub = Hub(turn_limit=0.05, beat_limit=1e9)
        room = hub.rooms[hub.create()[0]]
        await room.join("ana", send, time.monotonic())
        await room.handle("ana", "take", time.monotonic())
        task = asyncio.create_task(_ticker(hub, interval=0.01))
        await asyncio.sleep(0.2)
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    assert seen[-1]["type"] == "expired"


def test_the_ticker_outlives_an_exception_in_a_tick() -> None:
    class FlakyHub(Hub):
        calls = 0

        async def tick(self, now: float) -> None:
            FlakyHub.calls += 1
            if FlakyHub.calls == 1:
                raise RuntimeError("a bug in one tick")

    async def scenario() -> None:
        task = asyncio.create_task(_ticker(FlakyHub(turn_limit=60), interval=0.01))
        await asyncio.sleep(0.15)
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    assert FlakyHub.calls > 3  # it kept ticking after the failure
