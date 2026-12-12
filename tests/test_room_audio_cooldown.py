"""RoomAudio: after a real LiveKit failure the room leaves LiveKit alone for a cooldown (ADR 0016)."""

import asyncio

from ptt_call.audio_gate import RoomAudio
from tests.audio_support import FakeGate


def audio(gate: FakeGate) -> RoomAudio:
    room_audio = RoomAudio(gate, "r1")
    room_audio.call_timeout, room_audio.cooldown = (
        0.05,
        0.15,
    )  # fast for tests (2 s / 5 s in production)
    return room_audio


def test_after_a_failure_livekit_is_left_alone_for_a_cooldown() -> None:
    gate = FakeGate()
    gate.fail = True

    async def scenario() -> None:
        room_audio = audio(gate)
        await room_audio.follow("ana")
        await room_audio.follow("ana")  # inside the cooldown: no new call
        assert gate.attempts == 1
        await asyncio.sleep(0.2)
        await room_audio.follow("ana")  # cooldown over: tries again
        assert gate.attempts == 2

    asyncio.run(scenario())


def test_after_the_cooldown_the_speaker_gets_the_permission() -> None:
    gate = FakeGate()

    async def scenario() -> None:
        room_audio = audio(gate)
        gate.fail = True
        await room_audio.follow("ana")
        gate.fail = False
        await asyncio.sleep(0.2)
        await room_audio.follow("ana")

    asyncio.run(scenario())
    assert gate.calls == [("r1", "ana", True)]
