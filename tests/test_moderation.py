"""Moderation: powers pass the role check and are broadcast (ADR 0010, slice 3)."""

import asyncio

from ptt_call.moderation import Command
from ptt_call.room import Room
from tests.room_support import Inbox, setup


def moderated() -> tuple[Room, dict[str, Inbox]]:
    """ana = main moderator, bob = moderator, cy = speaker, dan = participant."""
    room, boxes = setup("ana", "bob", "cy", "dan")
    asyncio.run(room.claim_main("ana", 1))
    asyncio.run(room.appoint("ana", "bob", 2))
    asyncio.run(room.handle("cy", "take", 3))
    return room, boxes


def run(room: Room, actor: str, cmd: Command) -> None:
    asyncio.run(room.mod.run(actor, cmd, 10))


def test_main_moderator_cuts_the_speaker() -> None:
    room, boxes = moderated()
    run(room, "ana", Command("cut"))
    assert (boxes["dan"].msgs[-1]["type"], boxes["dan"].msgs[-1]["user"]) == (
        "cut",
        "cy",
    )
    assert room.floor.holder is None


def test_an_appointed_moderator_has_the_same_powers() -> None:
    room, boxes = moderated()
    run(room, "bob", Command("cut"))
    assert boxes["ana"].types()[-1] == "cut"


def test_participants_are_forbidden_and_nothing_changes() -> None:
    room, boxes = moderated()
    run(room, "dan", Command("cut"))
    assert boxes["dan"].types()[-1] == "forbidden"
    assert boxes["cy"].types()[-1] != "forbidden"  # private to the actor
    assert room.floor.holder == "cy"


def test_give_puts_a_connected_member_first_and_ignores_strangers() -> None:
    room, boxes = moderated()
    asyncio.run(room.handle("bob", "queue", 4))
    run(room, "ana", Command("give", target="dan"))
    assert room.floor.queue == ["dan", "bob"]
    sent = len(boxes["ana"].msgs)
    run(room, "ana", Command("give", target="ghost"))
    assert room.floor.queue == ["dan", "bob"] and len(boxes["ana"].msgs) == sent


def test_move_and_remove_manage_the_queue() -> None:
    room, _ = moderated()
    for user in ("bob", "dan"):
        asyncio.run(room.handle(user, "queue", 4))
    run(room, "ana", Command("move", target="dan", position=0))
    assert room.floor.queue == ["dan", "bob"]
    run(room, "ana", Command("remove", target="bob"))
    assert room.floor.queue == ["dan"]


def test_limits_are_broadcast_with_the_snapshot() -> None:
    room, boxes = moderated()
    run(room, "ana", Command("limits", turn=30))
    last = boxes["dan"].msgs[-1]
    assert (last["type"], last["limits"]) == ("limits", {"turn": 30, "claim": 7.0})


def test_powers_die_with_the_connection() -> None:
    room, _ = moderated()
    asyncio.run(room.leave("bob", 5))
    newcomer = Inbox()
    asyncio.run(room.join("bob", newcomer, 6))
    run(room, "bob", Command("cut"))
    assert newcomer.types()[-1] == "forbidden"
    assert room.floor.holder == "cy"
