"""Shared fakes and constants for the audio tests."""

import asyncio
from typing import Any, ClassVar

from ptt_call.audio_config import AudioConfig
from ptt_call.audio_types import ParticipantGone

SECRET = "s" * 40  # HS256 wants a long key
CFG = AudioConfig(url="ws://localhost:7880", key="devkey", secret=SECRET)
NAMES = ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")
CREDENTIALS = (CFG.url, CFG.key, CFG.secret)  # what goes into the environment


class FakeGate:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, bool]] = []
        self.deleted: list[str] = []
        self.roles: list[tuple[str, str, str]] = []
        self.agents: dict[str, str] = {}  # what list_agents answers
        self.invoked: list[tuple[str, str, str]] = []  # (room, agent, command)
        self.stopped: list[str] = []
        self.screens: list[
            tuple[str, str, bool]
        ] = []  # (room, person, may they speak) whose screen was stopped
        self.attempts = 0  # every call, successful or not
        self.fail = False  # LiveKit is down
        self.hang = False  # LiveKit does not answer
        self.gone = False  # the participant is not in LiveKit

    async def _behave(self) -> None:
        self.attempts += 1
        if self.hang:
            await asyncio.sleep(3600)
        if self.gone:
            raise ParticipantGone("not in LiveKit")
        if self.fail:
            raise RuntimeError("livekit is down")

    async def set_can_publish(self, room: str, identity: str, allowed: bool) -> None:
        await self._behave()
        self.calls.append((room, identity, allowed))

    async def set_role(self, room: str, identity: str, role: str) -> None:
        await self._behave()
        self.roles.append((room, identity, role))

    async def invoke_agent(self, room: str, name: str, command: str) -> None:
        await self._behave()
        self.invoked.append((room, name, command))

    async def stop_screen(self, room: str, identity: str, may_speak: bool) -> None:
        await self._behave()
        self.screens.append((room, identity, may_speak))

    async def stop_agents(self, room: str) -> None:
        await self._behave()
        self.stopped.append(room)

    async def list_agents(self, room: str) -> dict[str, str]:
        await self._behave()
        return dict(self.agents)

    async def delete_room(self, room: str) -> None:
        await self._behave()
        self.deleted.append(room)

    async def close(self) -> None:
        pass


class FakeRoomService:
    def __init__(self) -> None:
        self.requests: list[Any] = []
        self.deletions: list[Any] = []
        self.listed: Any = None  # what list_participants answers

    error: Exception | None = None  # raised by every call when set

    async def update_participant(self, request: Any) -> None:
        if self.error:
            raise self.error
        self.requests.append(request)

    async def list_participants(self, request: Any) -> Any:
        if self.error:
            raise self.error
        return self.listed

    async def delete_room(self, request: Any) -> None:
        if self.error:
            raise self.error
        self.deletions.append(request)


class FakeAPI:
    created: ClassVar[list["FakeAPI"]] = []
    error: ClassVar[Exception | None] = None

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.room, self.closed = FakeRoomService(), False
        self.room.error = FakeAPI.error
        FakeAPI.created.append(self)

    async def aclose(self) -> None:
        self.closed = True
