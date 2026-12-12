"""LiveKitGate sends the permission update to LiveKit (ADR 0011)."""

import asyncio

import pytest
from livekit import api

from ptt_call.livekit_gate import LiveKitGate
from tests.audio_support import CFG, FakeAPI


@pytest.fixture
def gate(monkeypatch: pytest.MonkeyPatch) -> LiveKitGate:
    monkeypatch.setattr(api, "LiveKitAPI", FakeAPI)
    FakeAPI.created = []
    FakeAPI.error = None
    return LiveKitGate(CFG)


def test_allowing_sends_publish_permission_for_the_microphone(
    gate: LiveKitGate,
) -> None:
    asyncio.run(gate.set_can_publish("r1", "ana", True))
    (request,) = FakeAPI.created[0].room.requests
    assert (request.room, request.identity) == ("r1", "ana")
    assert request.permission.can_publish and request.permission.can_subscribe
    assert list(request.permission.can_publish_sources) == [api.TrackSource.MICROPHONE]


def test_denying_keeps_listening_but_not_publishing(gate: LiveKitGate) -> None:
    asyncio.run(gate.set_can_publish("r1", "ana", False))
    permission = FakeAPI.created[0].room.requests[0].permission
    assert permission.can_publish is False and permission.can_subscribe is True


def test_one_shared_client_is_reused_and_closed_on_shutdown(gate: LiveKitGate) -> None:
    async def scenario() -> None:
        await gate.set_can_publish("r1", "ana", True)
        await gate.set_can_publish("r1", "ana", False)
        await gate.close()

    asyncio.run(scenario())
    assert len(FakeAPI.created) == 1 and FakeAPI.created[0].closed


def test_closing_a_gate_that_never_connected_is_fine() -> None:
    asyncio.run(LiveKitGate(CFG).close())


def test_deleting_a_room_asks_livekit_to_close_it(gate: LiveKitGate) -> None:
    asyncio.run(gate.delete_room("r1"))
    (request,) = FakeAPI.created[0].room.deletions
    assert request.room == "r1"
