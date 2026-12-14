"""The real LiveKit gate (HTTP API) and the Audio bundle the app wires up (ADR 0011)."""

import asyncio
from collections.abc import Sequence
from typing import NamedTuple, Self

from livekit import api

from ptt_call.audio_config import AudioConfig
from ptt_call.audio_types import Gate, ParticipantGone


class LiveKitGate:
    def __init__(self, cfg: AudioConfig) -> None:
        self._cfg = cfg
        self._api: api.LiveKitAPI | None = None

    def _client(self) -> api.LiveKitAPI:
        if self._api is None:  # lazy: its HTTP session needs a running event loop
            self._api = api.LiveKitAPI(self._cfg.url, self._cfg.key, self._cfg.secret)
        return self._api

    screen_pause = 1.0  # seconds a person's screen source stays taken away so LiveKit ends their share (ADR 0070)

    async def set_can_publish(self, room: str, identity: str, allowed: bool) -> None:
        sources = [
            api.TrackSource.CAMERA,
            api.TrackSource.SCREEN_SHARE,
        ]  # anyone may show their camera or screen (ADR 0061, 0069)
        if allowed:
            sources.insert(0, api.TrackSource.MICROPHONE)
        await self._permit(room, identity, sources)

    async def stop_screen(self, room: str, identity: str, may_speak: bool) -> None:
        """End somebody's shared screen: LiveKit unpublishes a source that is no longer allowed, then it is allowed again."""
        kept = [api.TrackSource.CAMERA]
        if may_speak:
            kept.insert(0, api.TrackSource.MICROPHONE)
        await self._permit(room, identity, kept)
        try:
            await asyncio.sleep(self.screen_pause)
        finally:  # never leave somebody without the right to share again
            await asyncio.shield(
                self._permit(room, identity, [*kept, api.TrackSource.SCREEN_SHARE])
            )

    async def _permit(
        self, room: str, identity: str, sources: Sequence[api.TrackSource | str]
    ) -> None:
        permission = api.ParticipantPermission(
            can_subscribe=True, can_publish=True, can_publish_sources=sources
        )
        request = api.UpdateParticipantRequest(
            room=room, identity=identity, permission=permission
        )
        try:
            await self._client().room.update_participant(request)
        except api.ServerError as error:
            if error.code == "not_found":
                raise ParticipantGone(identity) from error
            raise

    async def set_role(self, room: str, identity: str, role: str) -> None:
        """Put the person's meeting role on their LiveKit participant, where a voice agent can read it (ADR 0053)."""
        request = api.UpdateParticipantRequest(
            room=room, identity=identity, attributes={"role": role}
        )
        try:
            await self._client().room.update_participant(request)
        except api.ServerError as error:
            if error.code == "not_found":
                raise ParticipantGone(identity) from error
            raise

    async def list_agents(self, room: str) -> dict[str, str]:
        """The voice agents in the room: their name -> the heartbeat they last published ('' if none yet)."""
        try:
            listed = await self._client().room.list_participants(
                api.ListParticipantsRequest(room=room)
            )
        except api.ServerError as error:
            if error.code == "not_found":
                return {}  # no room yet, so no agent
            raise
        return {
            p.attributes.get("lk.agent_name", ""): p.attributes.get("ptt.beat", "")
            for p in listed.participants
            if p.kind == api.ParticipantInfo.Kind.AGENT
        }

    async def invoke_agent(self, room: str, name: str, command: str) -> None:
        """Send the voice agent into the room with one command; it answers once and leaves (ADR 0057)."""
        request = api.CreateAgentDispatchRequest(
            agent_name=name, room=room, metadata=command
        )
        await self._client().agent_dispatch.create_dispatch(request)

    async def stop_agents(self, room: str) -> None:
        """Remove every voice agent from the room: it stops talking at once."""
        try:
            listed = await self._client().room.list_participants(
                api.ListParticipantsRequest(room=room)
            )
        except api.ServerError as error:
            if error.code == "not_found":
                return
            raise
        for person in listed.participants:
            if person.kind == api.ParticipantInfo.Kind.AGENT:
                who = api.RoomParticipantIdentity(room=room, identity=person.identity)
                await self._client().room.remove_participant(who)

    async def delete_room(self, room: str) -> None:
        try:
            await self._client().room.delete_room(api.DeleteRoomRequest(room=room))
        except api.ServerError as error:
            if error.code != "not_found":  # an already-gone room is what we wanted
                raise

    async def close(self) -> None:
        if self._api is not None:
            await self._api.aclose()


class Audio(NamedTuple):
    cfg: AudioConfig
    gate: Gate

    @classmethod
    def from_env(cls) -> Self | None:
        cfg = AudioConfig.from_env()
        return cls(cfg, LiveKitGate(cfg)) if cfg else None
