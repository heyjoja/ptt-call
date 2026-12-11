"""Room/Hub: resilience and the room registry."""

import asyncio

from ptt_call.hub import Hub
from tests.room_support import Inbox, broken, setup


def test_dead_socket_does_not_break_broadcast() -> None:
    room, boxes = setup("bob")
    room.members["ghost"] = broken
    asyncio.run(room.handle("bob", "take", 1))
    assert boxes["bob"].types()[-1] == "granted"


def test_hub_reuses_rooms_and_drops_empty_ones() -> None:
    hub = Hub(turn_limit=60)
    assert hub.room("r") is hub.room("r")
    asyncio.run(hub.room("r").join("ana", Inbox(), 0))
    asyncio.run(hub.leave("r", "ana", 1))
    assert "r" not in hub.rooms


def test_hub_tick_reaches_all_rooms() -> None:
    hub = Hub(turn_limit=10, beat_limit=1e9)
    box = Inbox()
    asyncio.run(hub.room("r").join("ana", box, 0))
    asyncio.run(hub.room("r").handle("ana", "take", 0))
    asyncio.run(hub.tick(10))
    assert box.types()[-1] == "expired"
