"""Sessions: a dropped member keeps their place for a grace period and can resume (ADR 0017)."""

import asyncio

from ptt_call.room import Room
from tests.room_support import Inbox, setup


def crowd() -> tuple[Room, dict[str, Inbox]]:
    """ana = main moderator holding the floor, bob = moderator in the queue, cy = participant."""
    room, boxes = setup("ana", "bob", "cy")
    room.grace = 10.0
    asyncio.run(room.claim_main("ana", 1))
    asyncio.run(room.appoint("ana", "bob", 2))
    asyncio.run(room.handle("ana", "take", 3))
    asyncio.run(room.handle("bob", "queue", 4))
    return room, boxes


def test_each_member_gets_their_own_unguessable_token() -> None:
    room, _ = crowd()
    ana, bob = room.sessions.issue("ana"), room.sessions.issue("bob")
    assert ana != bob and len(ana) >= 20
    assert (
        room.sessions.user_for(ana) == "ana" and room.sessions.user_for("nope") is None
    )


def test_a_dropped_member_stays_present_and_nobody_is_told() -> None:
    room, boxes = crowd()
    seen = len(boxes["ana"].msgs)
    asyncio.run(room.sessions.detach("bob", room.members["bob"], 5))
    assert "bob" in room.members and len(boxes["ana"].msgs) == seen  # no `left`
    asyncio.run(room.handle("cy", "queue", 6))  # the room keeps working around them
    assert boxes["cy"].types()[-1] == "queued"


def test_the_name_is_reserved_during_the_grace_period() -> None:
    room, _ = crowd()
    asyncio.run(room.sessions.detach("bob", room.members["bob"], 5))
    try:
        asyncio.run(room.join("bob", Inbox(), 6))
    except ValueError:
        return
    raise AssertionError(
        "someone else took the name of a member who is only reconnecting"
    )


def test_resuming_swaps_the_connection_and_keeps_role_and_queue_place() -> None:
    room, boxes = crowd()
    asyncio.run(room.sessions.detach("bob", room.members["bob"], 5))
    fresh = Inbox()
    asyncio.run(room.sessions.resume("bob", fresh, 6))
    last = fresh.msgs[-1]
    assert (last["type"], last["queue"], last["roles"]["bob"]) == (
        "resumed",
        ["bob"],
        "moderator",
    )
    assert boxes["ana"].types()[-1] == "resumed" and sorted(room.members) == [
        "ana",
        "bob",
        "cy",
    ]


def test_a_stale_connection_cannot_detach_the_one_that_replaced_it() -> None:
    room, boxes = crowd()
    fresh = Inbox()
    old = asyncio.run(
        room.sessions.resume("bob", fresh, 5)
    )  # a live connection is replaced...
    assert old is boxes["bob"]  # ...and handed back so the caller can close it
    asyncio.run(
        room.sessions.detach("bob", boxes["bob"], 6)
    )  # the old socket finally noticing
    asyncio.run(room.tick(1000))
    assert room.members["bob"] is fresh  # still connected, never removed


def test_the_member_is_removed_after_the_grace_period_and_the_token_dies() -> None:
    room, boxes = crowd()
    token = room.sessions.issue("bob")
    asyncio.run(room.sessions.detach("bob", room.members["bob"], 5))
    asyncio.run(room.tick(14))
    assert "bob" in room.members
    asyncio.run(room.tick(15))
    assert "bob" not in room.members and ("left", "bob") in [
        (m["type"], m.get("user")) for m in boxes["ana"].msgs
    ]
    assert room.sessions.user_for(token) is None


def test_resuming_in_time_cancels_the_removal_and_leaving_forgets_the_token() -> None:
    room, _ = crowd()
    asyncio.run(room.sessions.detach("bob", room.members["bob"], 5))
    asyncio.run(room.sessions.resume("bob", Inbox(), 8))
    asyncio.run(room.tick(1000))
    assert "bob" in room.members
    token = room.sessions.issue("cy")
    asyncio.run(room.leave("cy", 9))
    assert room.sessions.user_for(token) is None
