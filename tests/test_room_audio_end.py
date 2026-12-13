"""RoomAudio.end closes the meeting's room in LiveKit (ADR 0014)."""

import asyncio

from ptt_call.audio_gate import RoomAudio
from ptt_call.null_audio import NullAudio
from tests.audio_support import FakeGate


def test_ending_deletes_the_livekit_room() -> None:
    gate = FakeGate()
    asyncio.run(RoomAudio(gate, "r1").end())
    assert gate.deleted == ["r1"]


def test_a_failing_delete_is_swallowed() -> None:
    gate = FakeGate()
    gate.fail = True
    asyncio.run(
        RoomAudio(gate, "r1").end()
    )  # must not raise: LiveKit expires empty rooms anyway
    assert gate.deleted == []


def test_null_audio_has_nothing_to_close() -> None:
    asyncio.run(NullAudio().end())
