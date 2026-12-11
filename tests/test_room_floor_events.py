"""Room: floor events reach the right people."""

import asyncio

from tests.room_support import setup


def test_request_is_broadcast_to_everyone() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.handle("ana", "take", 1))
    for box in boxes.values():
        last = box.msgs[-1]
        assert (last["type"], last["user"], last["holder"]) == ("granted", "ana", "ana")


def test_busy_floor_broadcasts_queued() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.handle("ana", "take", 1))
    asyncio.run(room.handle("bob", "queue", 2))
    assert boxes["ana"].msgs[-1]["type"] == "queued"
    assert boxes["ana"].msgs[-1]["queue"] == ["bob"]


def test_denied_goes_only_to_the_requester() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.handle("ana", "take", 1))
    asyncio.run(room.handle("bob", "take", 2))
    assert boxes["bob"].types()[-1] == "denied"
    assert boxes["ana"].types()[-1] == "granted"


def test_release_hands_floor_to_next() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.handle("ana", "take", 1))
    asyncio.run(room.handle("bob", "queue", 2))
    asyncio.run(room.handle("ana", "release", 3))
    assert boxes["bob"].types()[-2:] == ["released", "assigned"]


def test_cancel_leaves_the_queue() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.handle("ana", "take", 1))
    asyncio.run(room.handle("bob", "queue", 2))
    asyncio.run(room.handle("bob", "cancel", 3))
    assert boxes["ana"].types()[-1] == "dequeued"
    assert boxes["ana"].msgs[-1]["queue"] == []
