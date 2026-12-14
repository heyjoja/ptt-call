"""Room: the open-microphone switch (ADR 0028)."""

import asyncio
from typing import Any

from ptt_call.moderation import Command
from ptt_call.room import Room
from tests.room_support import Inbox, setup

ON, OFF = Command("duplex", on=True), Command("duplex", on=False)


class Recorder:
    def __init__(self) -> None:
        self.opened: list[frozenset[str]] = []
        self.speakers: list[str | None] = []
        self.forgotten: list[str] = []

    async def follow(self, speaker: str | None) -> None:
        self.speakers.append(speaker)

    async def open_to(self, users: frozenset[str]) -> None:
        self.opened.append(users)

    async def invoke(self, name: str, command: str) -> bool:
        return False

    async def silence(self) -> bool:
        return False

    def forget(self, user: str) -> None:
        self.forgotten.append(user)

    async def agents(self) -> frozenset[str] | None:
        return frozenset()

    async def stop_screen(self, user: str) -> bool:
        return False

    async def tag(self, user: str, role: str) -> None:
        return None

    async def end(self) -> None:
        return None


def meeting() -> tuple[Room, dict[str, Inbox], Recorder]:
    room, boxes = setup("ana", "bob", "cy")
    asyncio.run(room.claim_main("ana", 1))
    room.audio = rec = Recorder()
    return room, boxes, rec


def run(room: Room, actor: str, cmd: Command) -> None:
    asyncio.run(room.mod.run(actor, cmd, 10))


def last(box: Inbox) -> dict[str, Any]:
    return box.msgs[-1]


def test_the_snapshot_says_whether_the_conversation_is_open() -> None:
    room, boxes, _ = meeting()
    assert last(boxes["bob"])["duplex"] is False
    run(room, "ana", ON)
    assert (last(boxes["bob"])["type"], last(boxes["bob"])["duplex"]) == (
        "duplex",
        True,
    )
    run(room, "ana", OFF)
    assert last(boxes["cy"])["duplex"] is False


def test_only_moderators_can_flip_it() -> None:
    room, boxes, _ = meeting()
    run(room, "bob", ON)
    assert last(boxes["bob"])["type"] == "forbidden" and room.duplex is False


def test_opening_it_clears_the_floor_and_the_queue() -> None:
    room, _, _ = meeting()
    asyncio.run(room.handle("bob", "take", 2))
    asyncio.run(room.handle("cy", "queue", 3))
    run(room, "ana", ON)
    assert (room.floor.holder, room.floor.queue) == (None, [])


def test_while_open_the_floor_is_not_used() -> None:
    room, boxes, _ = meeting()
    run(room, "ana", ON)
    asyncio.run(room.handle("bob", "take", 11))
    asyncio.run(
        room.handle("cy", "queue", 12)
    )  # a raised hand: it lines up, it does not take the floor
    assert "denied" in boxes["bob"].types()
    assert last(boxes["cy"])["type"] == "queued"
    assert (
        room.floor.holder is None
        and room.floor.pending is None
        and room.floor.queue == []
    )


def test_closing_it_brings_back_the_floor() -> None:
    room, boxes, _ = meeting()
    run(room, "ana", ON)
    run(room, "ana", OFF)
    asyncio.run(room.handle("bob", "take", 12))
    assert last(boxes["bob"])["type"] == "granted"


def test_everyone_present_may_publish_while_open_and_nobody_after() -> None:
    room, _, rec = meeting()
    run(room, "ana", ON)
    assert rec.opened[-1] == {"ana", "bob", "cy"}
    run(room, "ana", OFF)
    assert rec.opened[-1] == frozenset()


def test_someone_who_joins_while_open_may_publish_at_once() -> None:
    room, _, rec = meeting()
    run(room, "ana", ON)
    asyncio.run(room.join("dan", Inbox(), 11))
    assert "dan" in rec.opened[-1]


def test_a_join_or_a_resume_makes_the_audio_forget_what_it_gave_that_person() -> None:
    import asyncio

    room, _boxes, recorder = meeting()
    asyncio.run(
        room.broadcast([("joined", "ana"), ("resumed", "bob"), ("queued", "cy")], 0)
    )
    assert recorder.forgotten[-2:] == ["ana", "bob"]
