"""Room: raised hands in open-microphone mode never give the floor (ADR 0028)."""

import asyncio
from typing import Any

from ptt_call.moderation import Command
from ptt_call.room import Room
from tests.room_support import Inbox, setup

ON, OFF = Command("duplex", on=True), Command("duplex", on=False)


def meeting() -> tuple[Room, dict[str, Inbox]]:
    room, boxes = setup("ana", "bob", "cy")
    asyncio.run(room.claim_main("ana", 1))
    asyncio.run(room.mod.run("ana", ON, 2))
    return room, boxes


def last(box: Inbox) -> dict[str, Any]:
    return box.msgs[-1]


def test_a_raised_hand_shows_in_the_queue_but_gives_nothing() -> None:
    room, boxes = meeting()
    asyncio.run(room.handle("bob", "queue", 3))
    snap = last(boxes["ana"])
    assert (snap["type"], snap["queue"]) == ("queued", ["bob"])
    assert (room.floor.holder, room.floor.pending, room.floor.queue) == (None, None, [])
    assert snap["holder"] is None and snap["pending"] is None


def test_hands_are_listed_in_the_order_they_went_up() -> None:
    room, boxes = meeting()
    asyncio.run(room.handle("cy", "queue", 3))
    asyncio.run(room.handle("bob", "queue", 4))
    assert last(boxes["ana"])["queue"] == ["cy", "bob"]


def test_lowering_a_hand_takes_it_out() -> None:
    room, boxes = meeting()
    asyncio.run(room.handle("bob", "queue", 3))
    asyncio.run(room.handle("bob", "cancel", 4))
    assert (last(boxes["ana"])["type"], last(boxes["ana"])["queue"]) == ("dequeued", [])


def test_a_moderator_reorders_and_removes_hands() -> None:
    room, boxes = meeting()
    for user in ("bob", "cy"):
        asyncio.run(room.handle(user, "queue", 3))
    asyncio.run(room.mod.run("ana", Command("move", "cy", 0), 5))
    assert last(boxes["bob"])["queue"] == ["cy", "bob"]
    asyncio.run(room.mod.run("ana", Command("remove", "cy"), 6))
    assert last(boxes["bob"])["queue"] == ["bob"]


def test_giving_the_floor_does_nothing_while_the_microphones_are_open() -> None:
    room, boxes = meeting()
    asyncio.run(room.mod.run("ana", Command("give", "bob"), 3))
    assert room.floor.pending is None and room.floor.queue == []
    assert last(boxes["bob"])["queue"] == []


def test_someone_who_leaves_lowers_their_hand() -> None:
    room, boxes = meeting()
    asyncio.run(room.handle("bob", "queue", 3))
    asyncio.run(room.leave("bob", 4))
    assert last(boxes["ana"])["queue"] == []


def test_closing_the_mode_lowers_every_hand_and_push_to_talk_is_as_before() -> None:
    room, boxes = meeting()
    asyncio.run(room.handle("bob", "queue", 3))
    asyncio.run(room.mod.run("ana", OFF, 4))
    assert last(boxes["cy"])["queue"] == []
    asyncio.run(room.handle("cy", "take", 5))
    asyncio.run(room.handle("bob", "queue", 6))  # now the real floor queue
    assert room.floor.holder == "cy" and room.floor.queue == ["bob"]
    assert last(boxes["ana"])["queue"] == ["bob"]


def test_opening_the_mode_starts_with_no_hands() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.claim_main("ana", 1))
    asyncio.run(room.handle("ana", "take", 2))
    asyncio.run(room.handle("bob", "queue", 3))  # a real floor queue
    asyncio.run(room.mod.run("ana", ON, 4))
    assert last(boxes["bob"])["queue"] == []
