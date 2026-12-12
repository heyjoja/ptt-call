"""RoomAudio: LiveKit is left alone for a cooldown only after repeated failures (ADR 0016, 0019)."""

import asyncio

from ptt_call.audio_gate import RoomAudio
from tests.audio_support import FakeGate


def audio(gate: FakeGate) -> RoomAudio:
    room_audio = RoomAudio(gate, "r1")
    room_audio.call_timeout, room_audio.cooldown = (
        0.05,
        0.15,
    )  # fast for tests (2 s / 3 s in production)
    return room_audio


def test_a_single_failure_is_retried_at_the_very_next_change() -> None:
    gate = FakeGate()

    async def scenario() -> None:
        room_audio = audio(gate)
        gate.fail = True
        await room_audio.follow("ana")  # one hiccup (Cloud sometimes takes over 2 s)...
        gate.fail = False
        await room_audio.follow("ana")  # ...must not cost the speaker the next seconds

    asyncio.run(scenario())
    assert gate.calls == [("r1", "ana", True)]


def test_two_failures_in_a_row_leave_livekit_alone_for_a_cooldown() -> None:
    gate = FakeGate()
    gate.fail = True

    async def scenario() -> None:
        room_audio = audio(gate)
        await room_audio.follow("ana")
        await room_audio.follow("ana")  # the second failure opens the breaker
        await room_audio.follow("ana")  # inside the cooldown: no new call
        assert gate.attempts == 2
        await asyncio.sleep(0.2)
        await room_audio.follow("ana")  # cooldown over: tries again
        assert gate.attempts == 3

    asyncio.run(scenario())


def test_a_success_in_between_resets_the_count() -> None:
    gate = FakeGate()

    async def scenario() -> None:
        room_audio = audio(gate)
        gate.fail = True
        await room_audio.follow("ana")
        gate.fail = False
        await room_audio.follow("ana")  # works: the count starts over
        gate.fail = True
        await room_audio.follow(None)  # one failure again, not two in a row
        gate.fail = False
        await room_audio.follow(None)

    asyncio.run(scenario())
    assert gate.calls == [("r1", "ana", True), ("r1", "ana", False)]


def test_after_the_cooldown_the_speaker_gets_the_permission() -> None:
    gate = FakeGate()

    async def scenario() -> None:
        room_audio = audio(gate)
        gate.fail = True
        await room_audio.follow("ana")
        await room_audio.follow("ana")  # breaker open
        gate.fail = False
        await asyncio.sleep(0.2)
        await room_audio.follow("ana")

    asyncio.run(scenario())
    assert gate.calls == [("r1", "ana", True)]
