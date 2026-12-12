"""Contracts between the room, the audio follower and the LiveKit gate (ADR 0011, 0014)."""

from typing import Protocol


class Gate(Protocol):
    async def set_can_publish(
        self, room: str, identity: str, allowed: bool
    ) -> None: ...

    async def delete_room(self, room: str) -> None: ...

    async def close(self) -> None: ...


class Follower(Protocol):
    async def follow(self, speaker: str | None) -> None: ...

    async def end(self) -> None: ...
