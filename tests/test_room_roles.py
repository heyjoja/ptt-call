"""Room: roles are announced to everyone, forbidden is private, roles die with the connection."""

import asyncio

from tests.room_support import Inbox, setup


def test_claim_main_is_broadcast_with_the_roles() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.claim_main("ana", 1))
    last = boxes["bob"].msgs[-1]
    assert (last["type"], last["user"], last["roles"]) == (
        "role",
        "ana",
        {"ana": "main"},
    )


def test_main_appoints_and_everyone_sees_it() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.claim_main("ana", 1))
    asyncio.run(room.appoint("ana", "bob", 2))
    for box in boxes.values():
        assert box.msgs[-1]["roles"] == {"ana": "main", "bob": "moderator"}


def test_forbidden_goes_only_to_the_actor() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.claim_main("ana", 1))
    asyncio.run(room.appoint("bob", "bob", 2))
    assert boxes["bob"].types()[-1] == "forbidden"
    assert boxes["ana"].types()[-1] == "role"


def test_main_revokes_a_moderator() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.claim_main("ana", 1))
    asyncio.run(room.appoint("ana", "bob", 2))
    asyncio.run(room.revoke("ana", "bob", 3))
    assert boxes["bob"].msgs[-1]["roles"] == {"ana": "main"}


def test_leaving_drops_the_role_so_a_namesake_is_a_participant() -> None:
    room, _ = setup("ana", "bob")
    asyncio.run(room.claim_main("ana", 1))
    asyncio.run(room.appoint("ana", "bob", 2))
    asyncio.run(room.leave("bob", 3))
    newcomer = Inbox()
    asyncio.run(room.join("bob", newcomer, 4))
    assert newcomer.msgs[-1]["roles"] == {"ana": "main"}
