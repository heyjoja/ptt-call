"""LiveKitGate sends the permission update to LiveKit (ADR 0011)."""

import asyncio
from typing import Any, ClassVar

import pytest
from livekit import api

from ptt_call.livekit_gate import LiveKitGate
from tests.audio_support import CFG


class FakeRoomService:
    def __init__(self) -> None:
        self.requests: list[Any] = []

    async def update_participant(self, request: Any) -> None:
        self.requests.append(request)


class FakeAPI:
    created: ClassVar[list["FakeAPI"]] = []

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.room, self.closed = FakeRoomService(), False
        FakeAPI.created.append(self)

    async def aclose(self) -> None:
        self.closed = True


@pytest.fixture
def gate(monkeypatch: pytest.MonkeyPatch) -> LiveKitGate:
    monkeypatch.setattr(api, "LiveKitAPI", FakeAPI)
    FakeAPI.created = []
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
