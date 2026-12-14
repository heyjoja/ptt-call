"""A moderator can stop somebody's shared screen (ADR 0070)."""

import asyncio

import pytest
from livekit import api

from ptt_call.audio_gate import RoomAudio
from ptt_call.livekit_gate import LiveKitGate
from ptt_call.moderation import Command
from ptt_call.room import Room
from tests.audio_support import CFG, FakeAPI, FakeGate
from tests.room_support import Inbox

STOP = Command("stop_screen", target="bob")


def meeting() -> tuple[Room, dict[str, Inbox], FakeGate]:
    gate, room = FakeGate(), Room(turn_limit=60, beat_limit=1e9)
    room.audio = RoomAudio(gate, "r1")
    boxes = {"ana": Inbox(), "bob": Inbox()}
    for user, box in boxes.items():
        asyncio.run(room.join(user, box, 0))
    asyncio.run(room.claim_main("ana", 0))
    return room, boxes, gate


def test_a_moderator_stops_a_screen_and_the_sharer_is_told() -> None:
    room, boxes, gate = meeting()
    asyncio.run(room.mod.run("ana", STOP, 1.0))
    assert gate.screens == [("r1", "bob", False)]
    assert boxes["bob"].msgs[-1]["type"] == "screen_stopped"
    assert boxes["bob"].msgs[-1]["user"] == "bob"


def test_somebody_who_holds_the_floor_keeps_the_right_to_speak() -> None:
    room, _boxes, gate = meeting()
    asyncio.run(room.handle("bob", "take", 1.0))
    asyncio.run(room.mod.run("ana", STOP, 2.0))
    assert gate.screens == [("r1", "bob", True)]


def test_a_participant_cannot_stop_a_screen_and_is_told_so() -> None:
    room, boxes, gate = meeting()
    asyncio.run(room.mod.run("bob", Command("stop_screen", target="ana"), 1.0))
    assert gate.screens == [] and boxes["bob"].msgs[-1]["type"] == "forbidden"


def test_nobody_absent_is_stopped() -> None:
    room, _boxes, gate = meeting()
    asyncio.run(room.mod.run("ana", Command("stop_screen", target="zoe"), 1.0))
    assert gate.screens == []


def test_the_gate_takes_the_screen_source_away_and_gives_it_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(api, "LiveKitAPI", FakeAPI)
    FakeAPI.created, FakeAPI.error = [], None
    gate = LiveKitGate(CFG)
    gate.screen_pause = 0.0
    asyncio.run(gate.stop_screen("r1", "bob", False))
    first, second = (r.permission for r in FakeAPI.created[0].room.requests)
    assert api.TrackSource.SCREEN_SHARE not in first.can_publish_sources
    assert api.TrackSource.SCREEN_SHARE in second.can_publish_sources
    assert api.TrackSource.MICROPHONE not in second.can_publish_sources
