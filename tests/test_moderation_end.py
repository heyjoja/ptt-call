"""Moderation: only the main moderator may end the meeting (ADR 0014)."""

import asyncio

from ptt_call.room import Room
from tests.room_support import Inbox, setup


def crowd() -> tuple[Room, dict[str, Inbox]]:
    """ana = main moderator, bob = appointed moderator, cy = participant."""
    room, boxes = setup("ana", "bob", "cy")
    asyncio.run(room.claim_main("ana", 1))
    asyncio.run(room.appoint("ana", "bob", 2))
    return room, boxes


def end(room: Room, actor: str) -> None:
    asyncio.run(room.mod.end(actor, 10))


def test_the_main_moderator_ends_the_meeting_for_everyone() -> None:
    room, boxes = crowd()
    end(room, "ana")
    assert room.ended
    for box in boxes.values():
        assert (box.msgs[-1]["type"], box.msgs[-1]["user"]) == ("ended", "ana")


def test_an_appointed_moderator_cannot_end_it() -> None:
    room, boxes = crowd()
    end(room, "bob")
    assert not room.ended
    assert (
        boxes["bob"].types()[-1] == "forbidden" and boxes["ana"].types()[-1] == "role"
    )


def test_a_participant_cannot_end_it() -> None:
    room, boxes = crowd()
    end(room, "cy")
    assert not room.ended and boxes["cy"].types()[-1] == "forbidden"
