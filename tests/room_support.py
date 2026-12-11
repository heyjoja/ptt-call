"""Shared fakes and builders for the room tests."""

import asyncio
from typing import Any

from ptt_call.room import Room

Msg = dict[str, Any]


class Inbox:
    def __init__(self) -> None:
        self.msgs: list[Msg] = []

    async def __call__(self, msg: Msg) -> None:
        self.msgs.append(msg)

    def types(self) -> list[str]:
        return [m["type"] for m in self.msgs]


async def broken(msg: Msg) -> None:
    raise RuntimeError("socket closed")


def setup(*users: str, beat_limit: float = 1e9) -> tuple[Room, dict[str, Inbox]]:
    room = Room(turn_limit=60, beat_limit=beat_limit)
    boxes = {u: Inbox() for u in users}
    for user, box in boxes.items():
        asyncio.run(room.join(user, box, 0))
    return room, boxes
