"""RoomAudio.open_to: in open-microphone mode everyone present may publish (ADR 0028)."""

import asyncio

from ptt_call.audio_gate import RoomAudio
from ptt_call.null_audio import NullAudio
from tests.audio_support import FakeGate


def open_to(audio: RoomAudio, *groups: set[str]) -> None:
    for users in groups:
        asyncio.run(audio.open_to(frozenset(users)))


def test_everyone_gets_the_permission_and_repeats_do_nothing() -> None:
    gate = FakeGate()
    open_to(RoomAudio(gate, "r1"), {"ana", "bob"}, {"ana", "bob"})
    assert sorted(gate.calls) == [("r1", "ana", True), ("r1", "bob", True)]


def test_closing_revokes_all_of_them() -> None:
    gate = FakeGate()
    open_to(RoomAudio(gate, "r1"), {"ana", "bob"}, set())
    assert sorted(c for c in gate.calls if not c[2]) == [
        ("r1", "ana", False),
        ("r1", "bob", False),
    ]


def test_a_newcomer_is_granted_without_touching_the_others() -> None:
    gate = FakeGate()
    open_to(RoomAudio(gate, "r1"), {"ana"}, {"ana", "bob"})
    assert gate.calls == [("r1", "ana", True), ("r1", "bob", True)]


def test_someone_gone_from_livekit_is_not_retried_forever() -> None:
    gate = FakeGate()
    audio = RoomAudio(gate, "r1")
    open_to(audio, {"ana"})
    gate.gone = True
    open_to(audio, set())
    gate.attempts = 0
    open_to(audio, set())
    assert gate.attempts == 0


def test_a_failing_gate_is_swallowed_and_retried_on_the_next_change() -> None:
    gate = FakeGate()
    audio = RoomAudio(gate, "r1")
    gate.fail = True
    open_to(audio, {"ana"})  # must not raise
    gate.fail = False
    audio._down_until = 0.0  # the breaker may have opened
    open_to(audio, {"ana"})
    assert gate.calls == [("r1", "ana", True)]


def test_the_null_audio_accepts_it_too() -> None:
    asyncio.run(NullAudio().open_to(frozenset({"ana"})))


def test_a_failing_livekit_stops_the_round_instead_of_trying_everyone() -> None:
    gate = FakeGate()
    gate.fail = True
    open_to(RoomAudio(gate, "r1"), {"ana", "bob", "cy", "dan"})
    assert gate.attempts == 2  # the breaker opens after two failures


def test_someone_who_comes_back_with_a_new_livekit_connection_is_given_the_right_again() -> (
    None
):
    import asyncio

    from ptt_call.audio_gate import RoomAudio
    from tests.audio_support import FakeGate

    gate = FakeGate()
    audio = RoomAudio(gate, "r1")
    asyncio.run(audio.open_to(frozenset({"ana"})))
    asyncio.run(audio.open_to(frozenset({"ana"})))  # nothing new: no second call
    assert gate.calls == [("r1", "ana", True)]
    audio.forget("ana")  # she reloaded the page: her new connection cannot publish yet
    asyncio.run(audio.open_to(frozenset({"ana"})))
    assert gate.calls == [("r1", "ana", True), ("r1", "ana", True)]


def test_a_speaker_who_reconnects_gets_the_floor_permission_again() -> None:
    import asyncio

    from ptt_call.audio_gate import RoomAudio
    from tests.audio_support import FakeGate

    gate = FakeGate()
    audio = RoomAudio(gate, "r1")
    asyncio.run(audio.follow("ana"))
    audio.forget("ana")
    asyncio.run(audio.follow("ana"))
    assert gate.calls.count(("r1", "ana", True)) == 2
