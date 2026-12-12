"""LiveKitGate: LiveKit's errors are mapped so callers can tell "not connected yet" from "down"."""

import asyncio

import pytest
from livekit import api

from ptt_call.audio_types import ParticipantGone
from ptt_call.livekit_gate import LiveKitGate
from tests.audio_support import CFG, FakeAPI


@pytest.fixture
def gate(monkeypatch: pytest.MonkeyPatch) -> LiveKitGate:
    monkeypatch.setattr(api, "LiveKitAPI", FakeAPI)
    FakeAPI.created = []
    FakeAPI.error = None
    return LiveKitGate(CFG)


def test_a_participant_who_is_not_in_livekit_is_reported_as_gone(
    gate: LiveKitGate,
) -> None:
    FakeAPI.error = api.ServerError(
        "not_found", "participant does not exist", status=404
    )
    with pytest.raises(ParticipantGone):
        asyncio.run(gate.set_can_publish("r1", "ana", True))


def test_other_livekit_errors_pass_through_untouched(gate: LiveKitGate) -> None:
    FakeAPI.error = api.ServerError("unavailable", "try later", status=503)
    with pytest.raises(api.ServerError):
        asyncio.run(gate.set_can_publish("r1", "ana", True))


def test_deleting_a_room_that_is_already_gone_is_fine(gate: LiveKitGate) -> None:
    FakeAPI.error = api.ServerError("not_found", "room does not exist", status=404)
    asyncio.run(gate.delete_room("r1"))


def test_other_errors_while_deleting_a_room_are_not_hidden(gate: LiveKitGate) -> None:
    FakeAPI.error = api.ServerError("unavailable", "try later", status=503)
    with pytest.raises(api.ServerError):
        asyncio.run(gate.delete_room("r1"))
