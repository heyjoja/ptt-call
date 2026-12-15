"""Hub + store: meetings are written to data/<code>/chat.sqlite and come back after a restart (ADR 0030)."""

import asyncio
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from ptt_call.hub import Hub
from ptt_call.moderation import Command
from tests.room_support import Inbox

OPENED: list[Hub] = []


@pytest.fixture(autouse=True)
def _close_stores() -> Iterator[None]:
    yield
    for hub in OPENED:
        for room in hub.rooms.values():
            room.store.close()
    OPENED.clear()


def hub_in(root: Path) -> Hub:
    hub = Hub(turn_limit=60)
    hub.data_dir = root
    OPENED.append(hub)
    return hub


def run_a_meeting(hub: Hub) -> tuple[str, str, str]:
    """ana (main), bob (moderator) and cy; open microphones with bob's and cy's hands up."""
    code, token = hub.create(0, 45, 5)
    room = hub.rooms[code]
    for step, user in enumerate(("ana", "bob", "cy"), 1):
        asyncio.run(room.join(user, Inbox(), step))
    asyncio.run(room.claim_main("ana", 4))
    resume = room.sessions.issue("ana")
    asyncio.run(room.appoint("ana", "bob", 5))
    asyncio.run(room.mod.run("ana", Command("duplex", on=True), 6))
    asyncio.run(room.handle("cy", "queue", 7))
    asyncio.run(room.handle("bob", "queue", 8))
    return code, token, resume


def test_a_meeting_is_written_to_its_own_folder_as_it_happens(tmp_path: Path) -> None:
    code, _, _ = run_a_meeting(hub_in(tmp_path))
    assert (tmp_path / code / "chat.sqlite").is_file()


def test_the_creator_token_is_never_written_in_clear(tmp_path: Path) -> None:
    code, token, resume = run_a_meeting(hub_in(tmp_path))
    blob = b"".join(p.read_bytes() for p in (tmp_path / code).iterdir())
    assert token.encode() not in blob and resume.encode() not in blob


def test_a_restarted_server_finds_the_meeting_again(tmp_path: Path) -> None:
    code, token, _ = run_a_meeting(hub_in(tmp_path))
    after = hub_in(tmp_path)  # a new process: nothing in memory
    room = after.get(code)
    assert room is not None and after.rooms[code] is room
    assert (room.floor.turn_limit, room.floor.claim_limit) == (45, 5)
    assert after.is_creator(code, token) and not after.is_creator(code, "wrong")


def test_the_mode_and_the_hands_come_back_in_order(tmp_path: Path) -> None:
    code, _, _ = run_a_meeting(hub_in(tmp_path))
    room = hub_in(tmp_path).get(code)
    assert (
        room is not None and room.duplex is True and room.hands.order == ["cy", "bob"]
    )


def test_the_people_come_back_as_reconnecting_with_their_roles(tmp_path: Path) -> None:
    code, _, _ = run_a_meeting(hub_in(tmp_path))
    room = hub_in(tmp_path).get(code)
    assert room is not None
    assert set(room.members) == {
        "ana",
        "bob",
        "cy",
    }  # their names stay taken while they reconnect
    assert room.roles.by_user == {"ana": "main", "bob": "moderator"}
    assert room.idle_since is None


def test_nobody_is_told_anything_while_they_are_away(tmp_path: Path) -> None:
    code, _, _ = run_a_meeting(hub_in(tmp_path))
    room = hub_in(tmp_path).get(code)
    assert room is not None
    asyncio.run(
        room.broadcast([("joined", "dan")], 0)
    )  # must not raise on the stand-in connections


def test_a_returning_person_is_recognised_by_their_session_token(
    tmp_path: Path,
) -> None:
    code, _, resume = run_a_meeting(hub_in(tmp_path))
    room = hub_in(tmp_path).get(code)
    assert room is not None
    assert (
        room.sessions.user_for(resume) == "ana"
        and room.sessions.user_for("guess") is None
    )


def test_those_who_never_return_are_removed_after_the_grace_period(
    tmp_path: Path,
) -> None:
    code, _, _ = run_a_meeting(hub_in(tmp_path))
    room = hub_in(tmp_path).get(code)
    assert room is not None
    asyncio.run(room.tick(time.monotonic() + 1000))
    assert not room.members and room.hands.order == []


def test_an_ended_meeting_is_not_restored(tmp_path: Path) -> None:
    hub = hub_in(tmp_path)
    code, _, _ = run_a_meeting(hub)
    asyncio.run(hub.rooms[code].mod.end("ana", 9))
    assert hub_in(tmp_path).get(code) is None


def test_a_meeting_that_expired_from_memory_can_be_reopened_from_disk(
    tmp_path: Path,
) -> None:
    hub = hub_in(tmp_path)
    code, _, _ = run_a_meeting(hub)
    asyncio.run(hub._drop(code, hub.rooms[code], 0.0))  # what the idle monitor does
    assert code not in hub.rooms
    again = hub.get(code)
    assert again is not None and again.duplex is True


def test_unknown_and_dangerous_codes_find_nothing(tmp_path: Path) -> None:
    hub = hub_in(tmp_path)
    run_a_meeting(hub)
    assert [hub.get(c) for c in ("nope", "..", "../etc", "a/b")] == [None] * 4


def test_without_a_data_folder_nothing_is_written(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.chdir(tmp_path)
    hub = Hub(turn_limit=60)
    code, _ = hub.create()
    asyncio.run(hub.rooms[code].join("ana", Inbox(), 1))
    assert list(tmp_path.iterdir()) == []
