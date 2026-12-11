"""Room: timeouts and heartbeat as seen by members."""

import asyncio

from tests.room_support import setup


def test_tick_broadcasts_expiry() -> None:
    room, boxes = setup("ana")
    asyncio.run(room.handle("ana", "take", 0))
    asyncio.run(room.tick(60))
    assert boxes["ana"].types()[-1] == "expired"


def test_tick_broadcasts_skipped_claim() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.handle("ana", "take", 0))
    asyncio.run(room.handle("bob", "queue", 1))
    asyncio.run(room.handle("ana", "release", 2))
    asyncio.run(room.tick(2 + 7))
    assert boxes["bob"].types()[-1] == "skipped"


def test_missing_heartbeat_broadcasts_lost() -> None:
    room, boxes = setup("ana", "bob", beat_limit=3)
    asyncio.run(room.handle("ana", "take", 0))
    asyncio.run(room.tick(3))
    assert boxes["bob"].types()[-1] == "lost"


def test_beat_action_keeps_holder_and_sends_nothing() -> None:
    room, boxes = setup("ana", "bob", beat_limit=3)
    asyncio.run(room.handle("ana", "take", 0))
    sent = len(boxes["bob"].msgs)
    asyncio.run(room.handle("ana", "beat", 2))
    asyncio.run(room.tick(4))
    assert len(boxes["bob"].msgs) == sent
    assert room.floor.holder == "ana"
