"""A voice agent is listed only while it is really there and alive (ADR 0054)."""

import asyncio
from typing import Any

from ptt_call.audio_gate import RoomAudio
from ptt_call.room import Room
from tests.audio_support import FakeGate
from tests.room_support import Inbox


def meeting() -> tuple[Room, Inbox, FakeGate]:
    gate, room, box = FakeGate(), Room(turn_limit=60, beat_limit=1e9), Inbox()
    room.audio, room.reserved = RoomAudio(gate, "r1"), ("Aimee",)
    asyncio.run(room.join("ana", box, 0))
    return room, box, gate


def guests(box: Inbox) -> Any:
    return box.msgs[-1]["guests"]


def test_the_agent_is_not_listed_until_it_has_sent_a_heartbeat() -> None:
    room, box, gate = meeting()
    gate.agents = {"Aimee": ""}  # in the room, still loading
    asyncio.run(room.tick(10))
    assert list(room.guests) == []
    gate.agents = {"Aimee": "1"}
    asyncio.run(room.tick(20))
    assert list(room.guests) == ["Aimee"] and guests(box) == ["Aimee"]


def test_a_hung_agent_disappears_and_one_that_beats_again_comes_back() -> None:
    room, box, gate = meeting()
    gate.agents = {"Aimee": "1"}
    asyncio.run(room.tick(10))
    audio = room.audio
    assert isinstance(audio, RoomAudio)
    audio.beat_timeout = 0.0  # any silence counts as hung
    asyncio.run(room.tick(20))  # the same heartbeat again: nothing new
    assert list(room.guests) == [] and guests(box) == []
    gate.agents = {"Aimee": "2"}
    audio.beat_timeout = 15.0
    asyncio.run(room.tick(30))
    assert list(room.guests) == ["Aimee"]


def test_an_agent_that_left_the_room_is_not_listed() -> None:
    room, _box, gate = meeting()
    gate.agents = {"Aimee": "1"}
    asyncio.run(room.tick(10))
    gate.agents = {}
    asyncio.run(room.tick(20))
    assert list(room.guests) == []


def test_when_livekit_cannot_be_asked_the_list_stays_as_it_was() -> None:
    room, _box, gate = meeting()
    gate.agents = {"Aimee": "1"}
    asyncio.run(room.tick(10))
    gate.fail = True
    asyncio.run(room.tick(20))
    assert list(room.guests) == ["Aimee"]


def test_only_the_reserved_names_are_listed_and_it_looks_every_three_seconds() -> None:
    room, _box, gate = meeting()
    gate.agents = {"Other": "1", "Aimee": "1"}
    asyncio.run(room.tick(10))
    assert list(room.guests) == ["Aimee"]
    before = gate.attempts
    asyncio.run(room.tick(11))  # too soon
    assert gate.attempts == before
