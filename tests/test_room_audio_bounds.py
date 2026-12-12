"""RoomAudio: LiveKit calls are bounded, and a speaker who is not in LiveKit yet is not an outage (ADR 0016)."""

import asyncio
import time

from ptt_call.audio_gate import RoomAudio
from tests.audio_support import FakeGate


def audio(gate: FakeGate) -> RoomAudio:
    room_audio = RoomAudio(gate, "r1")
    room_audio.call_timeout, room_audio.cooldown = (
        0.05,
        0.15,
    )  # fast for tests (2 s / 5 s in production)
    return room_audio


def test_a_call_that_never_answers_is_cut_off_and_the_floor_moves_on() -> None:
    gate = FakeGate()
    gate.hang = True
    started = time.monotonic()
    asyncio.run(audio(gate).follow("ana"))
    assert time.monotonic() - started < 1.0  # not the SDK's 10 s


def test_closing_the_room_is_bounded_too() -> None:
    gate = FakeGate()
    gate.hang = True
    started = time.monotonic()
    asyncio.run(audio(gate).end())
    assert time.monotonic() - started < 1.0


def test_a_speaker_not_yet_in_livekit_does_not_start_a_cooldown() -> None:
    gate = FakeGate()

    async def scenario() -> None:
        room_audio = audio(gate)
        gate.gone = True
        await room_audio.follow("ana")  # still connecting to LiveKit
        gate.gone = False
        await room_audio.follow("ana")  # connected a moment later: granted at once

    asyncio.run(scenario())
    assert gate.calls == [("r1", "ana", True)]


def test_revoking_someone_who_already_left_livekit_counts_as_done() -> None:
    gate = FakeGate()

    async def scenario() -> None:
        room_audio = audio(gate)
        await room_audio.follow("ana")
        gate.gone = True
        await room_audio.follow(None)
        gate.gone = False
        await room_audio.follow(None)  # nothing left to revoke: no retry loop

    asyncio.run(scenario())
    assert gate.attempts == 2  # the grant, and one revoke that found nobody
