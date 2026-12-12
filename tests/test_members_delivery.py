"""Members.deliver reaches everyone at once: a slow client does not hold up the rest (ADR 0016)."""

import asyncio
from typing import Any

from ptt_call.members import Members

Msg = dict[str, Any]


class Client:
    """A fake connection that records its name when it gets a message, optionally after a gate opens."""

    def __init__(
        self, name: str, got: list[str], gate: asyncio.Event | None = None
    ) -> None:
        self.name, self.got, self.gate = name, got, gate

    async def __call__(self, msg: Msg) -> None:
        if self.gate:
            await self.gate.wait()
        self.got.append(self.name)


class Broken:
    async def __call__(self, msg: Msg) -> None:
        raise RuntimeError("socket closed")


async def slow_and_fast(got: list[str]) -> None:
    release = asyncio.Event()
    members = Members(ana=Client("slow", got, release), bob=Client("fast", got))
    task = asyncio.create_task(members.deliver(["ana", "bob"], {"type": "x"}))
    await asyncio.sleep(0.01)
    assert (
        got == ["fast"] and not task.done()
    )  # bob already has it, ana is still pending
    release.set()
    await task


def test_a_client_that_is_slow_does_not_delay_the_others() -> None:
    got: list[str] = []
    asyncio.run(slow_and_fast(got))
    assert got == ["fast", "slow"]


def test_a_failing_client_does_not_stop_the_others() -> None:
    got: list[str] = []
    members = Members(ana=Broken(), bob=Client("fine", got))
    asyncio.run(members.deliver(["ana", "bob", "nobody"], {"type": "x"}))
    assert got == ["fine"]
