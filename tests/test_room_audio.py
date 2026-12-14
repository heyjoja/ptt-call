"""Room: the publish permission changes before the floor event reaches anyone (ADR 0011)."""

import asyncio
from typing import Any

from ptt_call.room import Room

Timeline = list[tuple[str, Any]]


class RecordingAudio:
    def __init__(self, timeline: Timeline) -> None:
        self.timeline = timeline

    async def follow(self, speaker: str | None) -> None:
        self.timeline.append(("follow", speaker))

    async def open_to(self, users: frozenset[str]) -> None:
        return None

    async def invoke(self, name: str, command: str) -> bool:
        return False

    async def silence(self) -> bool:
        return False

    def forget(self, user: str) -> None:
        return None

    async def agents(self) -> frozenset[str] | None:
        return frozenset()

    async def stop_screen(self, user: str) -> bool:
        return False

    async def tag(self, user: str, role: str) -> None:
        return None

    async def end(self) -> None:
        self.timeline.append(("end", None))


def make() -> tuple[Room, Timeline]:
    timeline: Timeline = []
    room = Room(turn_limit=60, beat_limit=1e9)
    room.audio = RecordingAudio(timeline)

    async def send(msg: dict[str, Any]) -> None:
        timeline.append(("msg", msg["type"]))

    for user in ("ana", "bob"):
        asyncio.run(room.join(user, send, 0))
    timeline.clear()
    return room, timeline


def test_permission_is_set_before_granted_is_delivered() -> None:
    room, timeline = make()
    asyncio.run(room.handle("ana", "take", 1))
    assert timeline.index(("follow", "ana")) < timeline.index(("msg", "granted"))


def test_release_and_expiry_and_leaving_take_the_permission_away() -> None:
    room, timeline = make()
    asyncio.run(room.handle("ana", "take", 1))
    asyncio.run(room.handle("ana", "release", 2))
    assert ("follow", None) in timeline[2:]
    asyncio.run(room.handle("bob", "take", 3))
    asyncio.run(room.tick(100))  # turn limit passed
    assert timeline[-1][1] == "expired" and ("follow", None) in timeline[-6:]
    asyncio.run(room.handle("ana", "take", 101))
    timeline.clear()
    asyncio.run(room.leave("ana", 102))
    assert timeline[0] == ("follow", None)


def test_the_next_speaker_gets_the_permission_when_the_floor_moves_on() -> None:
    room, timeline = make()
    asyncio.run(room.handle("ana", "take", 1))
    asyncio.run(room.handle("bob", "queue", 2))
    timeline.clear()
    asyncio.run(room.handle("ana", "release", 3))
    asyncio.run(room.handle("bob", "take", 4))
    assert [t for t in timeline if t[0] == "follow"] == [
        ("follow", None),
        ("follow", "bob"),
    ]


def test_a_room_without_audio_configured_just_works() -> None:
    room = Room(turn_limit=60, beat_limit=1e9)

    async def send(msg: dict[str, Any]) -> None:
        pass

    asyncio.run(room.join("ana", send, 0))
    asyncio.run(room.handle("ana", "take", 1))
    assert room.floor.holder == "ana"
