"""Room: who is connected."""

import asyncio

import pytest

from tests.room_support import Inbox, setup


def test_join_sends_snapshot_with_members() -> None:
    _, boxes = setup("ana")
    assert boxes["ana"].msgs == [
        {
            "type": "joined",
            "user": "ana",
            "holder": None,
            "pending": None,
            "queue": [],
            "remaining": None,
            "members": ["ana"],
            "roles": {},
            "limits": {"turn": 60, "claim": 7.0},
            "duplex": False,
            "elapsed": 0.0,
            "board": False,
            "title": "",
            "agenda": [],
            "poll": None,
            "guests": [],
            "reserved": [],
        }
    ]


def test_join_is_broadcast_to_existing_members() -> None:
    _, boxes = setup("ana", "bob")
    last = boxes["ana"].msgs[-1]
    assert (last["type"], last["user"], last["members"]) == (
        "joined",
        "bob",
        ["ana", "bob"],
    )


def test_leave_broadcasts_updated_members() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.leave("bob", 1))
    last = boxes["ana"].msgs[-1]
    assert (last["type"], last["user"], last["members"]) == ("left", "bob", ["ana"])


def test_duplicate_name_is_rejected() -> None:
    room, _ = setup("ana")
    with pytest.raises(ValueError):
        asyncio.run(room.join("ana", Inbox(), 0))


def test_leaving_holder_frees_floor_and_removes_member() -> None:
    room, boxes = setup("ana", "bob")
    asyncio.run(room.handle("ana", "take", 1))
    asyncio.run(room.leave("ana", 2))
    assert "ana" not in room.members
    assert boxes["bob"].types()[-1] == "released"
