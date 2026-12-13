"""Room: signal changes reach everyone in one small message, and a steady link costs nothing (ADR 0032)."""

import asyncio
import json

from tests.room_support import Inbox, setup


def signals_of(box: Inbox) -> list[dict[str, int]]:
    return [m["levels"] for m in box.msgs if m["type"] == "signal"]


def test_a_changed_bit_reaches_everyone_in_the_next_tick_as_one_tiny_message() -> None:
    room, boxes = setup("ana", "bob", "cy")
    room.signals.note("bob", 1, 1)
    asyncio.run(room.tick(1.5))
    assert signals_of(boxes["ana"]) == [{"bob": 2}] == signals_of(boxes["cy"])
    message = next(m for m in boxes["ana"].msgs if m["type"] == "signal")
    assert (
        len(json.dumps(message)) < 60
    )  # no snapshot of the whole room, just the change


def test_a_steady_link_sends_nothing_however_long_the_meeting_lasts() -> None:
    room, boxes = setup("ana", "bob")
    room.signals.note("bob", 1, 0)
    asyncio.run(room.tick(0.5))
    before = len(boxes["ana"].msgs)
    for beat in range(1, 100):  # heartbeats every 5 s, a tick every 0.5 s in between
        room.signals.heard("bob", beat * 5)
        room.signals.heard("ana", beat * 5)
        for step in range(10):
            asyncio.run(room.tick(beat * 5 + step * 0.5))
    assert len(boxes["ana"].msgs) == before


def test_silence_is_announced_when_it_starts_to_matter() -> None:
    room, boxes = setup("ana", "bob")
    room.signals.note("bob", 1, 0)
    room.signals.heard("ana", 0)
    asyncio.run(room.tick(0.5))
    for now in (5, 7.6, 10, 12.6, 20):
        room.signals.heard(
            "ana", now
        )  # ana keeps talking to the server, bob went quiet
        asyncio.run(room.tick(now))
    assert signals_of(boxes["ana"]) == [{"bob": 2}, {"bob": 1}, {"bob": 0}]


def test_changes_of_several_people_in_one_tick_share_one_message() -> None:
    room, boxes = setup("ana", "bob", "cy")
    room.signals.note("bob", 0, 1)
    room.signals.note("cy", 1, 1)
    asyncio.run(room.tick(1))
    assert signals_of(boxes["ana"]) == [{"bob": 0, "cy": 2}]


def test_someone_who_leaves_is_no_longer_tracked() -> None:
    room, boxes = setup("ana", "bob")
    room.signals.note("bob", 1, 0)
    asyncio.run(room.leave("bob", 1))
    asyncio.run(room.tick(2))
    assert signals_of(boxes["ana"]) == [] and "bob" not in room.signals.levels(2)


def test_joining_starts_the_silence_clock() -> None:
    room, _ = setup("ana")  # joined at 0 with no bit yet
    assert room.signals.level("ana", 3) is None
    assert room.signals.level("ana", 13) == 0  # a client that never reports ends up red
