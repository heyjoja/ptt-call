"""Room/Hub: resilience and ticking every meeting."""

import asyncio

import pytest

from ptt_call.hub import Hub
from tests.room_support import Inbox, broken, setup


def test_dead_socket_does_not_break_broadcast() -> None:
    room, boxes = setup("bob")
    room.members["ghost"] = broken
    asyncio.run(room.handle("bob", "take", 1))
    assert boxes["bob"].types()[-1] == "granted"


def test_hub_tick_reaches_all_meetings() -> None:
    hub = Hub(turn_limit=10, beat_limit=1e9)
    room = hub.rooms[hub.create()[0]]
    box = Inbox()
    asyncio.run(room.join("ana", box, 0))
    asyncio.run(room.handle("ana", "take", 0))
    asyncio.run(hub.tick(10))
    assert box.types()[-1] == "expired"


def test_a_reserved_name_cannot_be_taken_by_a_person() -> None:
    room, _ = setup("ana")
    room.reserved = ("Aimee",)
    with pytest.raises(ValueError):
        asyncio.run(room.join("Aimee", Inbox(), 0))
