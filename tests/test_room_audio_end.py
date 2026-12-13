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


def test_tagging_a_role_reaches_livekit_and_a_missing_person_or_outage_is_ignored() -> (
    None
):
    import asyncio

    from ptt_call.audio_gate import RoomAudio
    from tests.audio_support import FakeGate

    gate = FakeGate()
    audio = RoomAudio(gate, "r1")
    asyncio.run(audio.tag("ana", "main"))
    assert gate.roles == [("r1", "ana", "main")]
    gate.gone = True
    asyncio.run(
        audio.tag("bob", "moderator")
    )  # not in LiveKit yet: nothing to do, no error
    gate.gone, gate.fail = False, True
    asyncio.run(audio.tag("bob", "moderator"))  # LiveKit is down: logged, never raised
    assert gate.roles == [("r1", "ana", "main")]
