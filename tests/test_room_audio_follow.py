"""RoomAudio follows the speaker through the gate (ADR 0011)."""

import asyncio
import logging

import pytest

from ptt_call.audio_gate import RoomAudio
from ptt_call.null_audio import NullAudio
from tests.audio_support import FakeGate


def follow(audio: RoomAudio, *speakers: str | None) -> None:
    for speaker in speakers:
        asyncio.run(audio.follow(speaker))


def test_a_new_speaker_gets_permission_to_publish() -> None:
    gate = FakeGate()
    follow(RoomAudio(gate, "r1"), "ana")
    assert gate.calls == [("r1", "ana", True)]


def test_changing_speaker_revokes_the_old_one_first() -> None:
    gate = FakeGate()
    follow(RoomAudio(gate, "r1"), "ana", "bob")
    assert gate.calls[1:] == [("r1", "ana", False), ("r1", "bob", True)]


def test_nobody_speaking_revokes_and_repeats_do_nothing() -> None:
    gate = FakeGate()
    audio = RoomAudio(gate, "r1")
    follow(audio, "ana", "ana", None, None)
    assert gate.calls == [("r1", "ana", True), ("r1", "ana", False)]


def test_a_failing_gate_is_swallowed_and_retried_on_the_next_change() -> None:
    gate = FakeGate()
    audio = RoomAudio(gate, "r1")
    audio.cooldown = 0.0  # retry at once; the cooldown itself is covered in test_room_audio_resilience
    gate.fail = True
    follow(audio, "ana")  # must not raise: the floor keeps working without audio
    gate.fail = False
    follow(audio, "ana")
    assert gate.calls == [("r1", "ana", True)]


def test_a_failed_revoke_is_retried_before_the_next_speaker_is_granted() -> None:
    gate = FakeGate()
    audio = RoomAudio(gate, "r1")
    audio.cooldown = 0.0
    follow(audio, "ana")
    gate.fail = True
    follow(audio, None)  # the revoke fails: as far as we know ana can still publish
    gate.fail = False
    follow(audio, "bob")
    assert gate.calls[1:] == [("r1", "ana", False), ("r1", "bob", True)]


def test_null_audio_does_nothing() -> None:
    asyncio.run(NullAudio().follow("ana"))


def test_a_failing_gate_is_reported_once_not_on_every_retry(
    caplog: pytest.LogCaptureFixture,
) -> None:
    gate = FakeGate()
    gate.fail = True
    audio = RoomAudio(gate, "r1")
    with caplog.at_level(logging.DEBUG, logger="ptt_call.audio_gate"):
        follow(audio, "ana", "ana", "ana", "ana")  # the room ticker retries every 0.5 s
    warnings = [r for r in caplog.records if r.levelno >= logging.WARNING]
    assert len(warnings) == 1


def test_a_new_failure_after_a_success_is_reported_again(
    caplog: pytest.LogCaptureFixture,
) -> None:
    gate = FakeGate()
    audio = RoomAudio(gate, "r1")
    audio.cooldown = 0.0
    with caplog.at_level(logging.WARNING, logger="ptt_call.audio_gate"):
        gate.fail = True
        follow(audio, "ana")
        gate.fail = False
        follow(audio, "ana")  # recovered
        follow(audio, "bob")
        gate.fail = True
        follow(audio, None)
    assert len(caplog.records) == 2
