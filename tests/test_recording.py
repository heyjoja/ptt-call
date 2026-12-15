"""A moderator records the call: one egress per microphone track, everybody is told (ADR 0084)."""

import asyncio

import pytest
from pydantic import ValidationError

from ptt_call.room import Room
from ptt_call.session import ClientMsg
from tests.room_support import Inbox


class FakeRecordings:
    def __init__(self) -> None:
        self.tracks: dict[str, str] = {}  # track id -> who publishes it
        self.started: list[tuple[str, str]] = []
        self.stopped: list[str] = []
        self.fail = False

    async def audio_tracks(self, room: str) -> dict[str, str]:
        return dict(self.tracks)

    async def start(self, room: str, track_id: str) -> str:
        if self.fail:
            raise RuntimeError("egress refused")
        self.started.append((room, track_id))
        return f"EG_{track_id}"

    async def stop(self, egress_id: str) -> None:
        self.stopped.append(egress_id)


def meeting(available: bool = True) -> tuple[Room, dict[str, Inbox], FakeRecordings]:
    room, gate = Room(turn_limit=60, beat_limit=1e9), FakeRecordings()
    if available:
        room.recorder.use(gate, "r1")
    boxes = {"ana": Inbox(), "bob": Inbox()}
    for user, box in boxes.items():
        asyncio.run(room.join(user, box, 0))
    asyncio.run(room.claim_main("ana", 0))
    return room, boxes, gate


def act(room: Room, user: str, on: bool) -> None:
    asyncio.run(room.recorder.act(user, on, 1.0))


def tick(room: Room, now: float = 2.0) -> None:
    asyncio.run(room.recorder.tick(now))


def test_nothing_is_recorded_until_a_moderator_starts_it() -> None:
    room, _, gate = meeting()
    gate.tracks = {"TR_1": "ana"}
    tick(room)
    assert gate.started == [] and room._snapshot(0)["recording"] is False


def test_a_moderator_starts_it_and_everybody_is_told() -> None:
    room, boxes, _ = meeting()
    act(room, "ana", True)
    assert boxes["bob"].msgs[-1]["type"] == "recording"
    assert boxes["bob"].msgs[-1]["recording"] is True


def test_a_participant_cannot_start_it_and_is_told_so() -> None:
    room, boxes, gate = meeting()
    act(room, "bob", True)
    assert boxes["bob"].types()[-1] == "forbidden" and not room.recorder.on
    gate.tracks = {"TR_1": "bob"}
    tick(room)
    assert gate.started == []


def test_without_storage_it_is_not_available_and_cannot_start() -> None:
    room, boxes, _ = meeting(available=False)
    assert room._snapshot(0)["can_record"] is False
    act(room, "ana", True)
    assert not room.recorder.on and boxes["ana"].types()[-1] == "forbidden"


def test_every_microphone_track_is_recorded_once() -> None:
    room, _, gate = meeting()
    act(room, "ana", True)
    gate.tracks = {"TR_1": "ana"}
    tick(room)
    tick(room, 3.0)
    gate.tracks = {"TR_1": "ana", "TR_2": "bob"}
    tick(room, 4.0)
    assert gate.started == [("r1", "TR_1"), ("r1", "TR_2")]


def test_stopping_ends_every_egress_and_a_restart_records_again() -> None:
    room, boxes, gate = meeting()
    act(room, "ana", True)
    gate.tracks = {"TR_1": "ana"}
    tick(room)
    act(room, "ana", False)
    assert gate.stopped == ["EG_TR_1"] and boxes["bob"].msgs[-1]["recording"] is False
    act(room, "ana", True)
    tick(room, 3.0)
    assert len(gate.started) == 2


def test_a_track_that_could_not_be_recorded_is_not_retried_every_tick() -> None:
    room, _, gate = meeting()
    act(room, "ana", True)
    gate.tracks, gate.fail = {"TR_1": "ana"}, True
    tick(room)
    gate.fail = False
    tick(room, 3.0)
    assert gate.started == []


def test_a_broken_gate_never_breaks_the_meeting() -> None:
    room, _, gate = meeting()
    act(room, "ana", True)

    async def boom(room: str) -> dict[str, str]:
        raise RuntimeError("down")

    gate.audio_tracks = boom  # type: ignore[method-assign]
    tick(room)
    act(room, "ana", False)
    assert not room.recorder.on


def test_a_record_message_needs_the_on_field() -> None:
    assert ClientMsg.model_validate({"type": "record", "on": True}).on is True
    with pytest.raises(ValidationError):
        ClientMsg.model_validate({"type": "record"})
