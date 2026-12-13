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


def test_a_role_goes_to_livekit_as_a_participant_attribute(gate: LiveKitGate) -> None:
    asyncio.run(gate.set_role("r1", "ana", "moderator"))
    (request,) = FakeAPI.created[0].room.requests
    assert (request.room, request.identity) == ("r1", "ana")
    assert dict(request.attributes) == {"role": "moderator"}


def test_tagging_someone_who_is_not_in_livekit_says_so_and_other_errors_pass(
    gate: LiveKitGate,
) -> None:
    from ptt_call.audio_types import ParticipantGone

    FakeAPI.error = api.ServerError("not_found", "no such participant", status=404)
    with pytest.raises(ParticipantGone):
        asyncio.run(gate.set_role("r1", "ana", "main"))
    FakeAPI.created[0].room.error = api.ServerError(
        "unavailable", "try later", status=503
    )
    with pytest.raises(api.ServerError):
        asyncio.run(gate.set_role("r1", "ana", "main"))


def test_voice_agents_are_listed_with_their_heartbeat_and_a_missing_room_means_none(
    gate: LiveKitGate,
) -> None:
    from types import SimpleNamespace as NS

    agent = NS(
        kind=api.ParticipantInfo.Kind.AGENT,
        attributes={"lk.agent_name": "Aimee", "ptt.beat": "7"},
    )
    person = NS(kind=api.ParticipantInfo.Kind.STANDARD, attributes={})
    FakeAPI.created = []
    asyncio.run(gate.set_role("r1", "ana", "main"))  # makes the client
    FakeAPI.created[0].room.listed = NS(participants=[person, agent])
    assert asyncio.run(gate.list_agents("r1")) == {"Aimee": "7"}
    FakeAPI.created[0].room.error = api.ServerError("not_found", "no room", status=404)
    assert asyncio.run(gate.list_agents("r1")) == {}
    FakeAPI.created[0].room.error = api.ServerError(
        "unavailable", "try later", status=503
    )
    with pytest.raises(api.ServerError):
        asyncio.run(gate.list_agents("r1"))
