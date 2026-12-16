"""A moderator does not give the floor to themselves from their own card (ADR 0115)."""

import asyncio

from ptt_call.moderation import Command
from tests.room_support import setup


def test_a_moderator_cannot_give_the_floor_to_themselves() -> None:
    room, _ = setup("ana", "bob")
    asyncio.run(room.claim_main("ana", 0.0))
    asyncio.run(room.mod.run("ana", Command("give", "ana", 0, None, None, False), 1.0))
    assert room.floor.holder is None


def test_a_moderator_still_gives_the_floor_to_somebody_else() -> None:
    room, _ = setup("ana", "bob")
    asyncio.run(room.claim_main("ana", 0.0))
    asyncio.run(room.mod.run("ana", Command("give", "bob", 0, None, None, False), 1.0))
    assert "bob" in (room.floor.holder, room.floor.pending)
