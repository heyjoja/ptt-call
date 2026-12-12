"""Server-side lock on who may publish audio: only the floor holder (ADR 0011)."""

import logging
from typing import Protocol

log = logging.getLogger(__name__)


class Gate(Protocol):
    async def set_can_publish(
        self, room: str, identity: str, allowed: bool
    ) -> None: ...

    async def close(self) -> None: ...


class Follower(Protocol):
    async def follow(self, speaker: str | None) -> None: ...


class NullAudio:
    """Used when LiveKit is not configured: the floor works, there is just no sound."""

    async def follow(self, speaker: str | None) -> None:
        return None


class RoomAudio:
    def __init__(self, gate: Gate, room: str) -> None:
        self._gate, self._room = gate, room
        self._speaker: str | None = None

    async def follow(self, speaker: str | None) -> None:
        if speaker == self._speaker:
            return
        # revoke first; the old speaker may be gone from LiveKit already
        await self._try(self._speaker, False)
        if await self._try(speaker, True):
            self._speaker = speaker
        # shortcut: a failed revoke is only logged, not retried; harden with a reconcile loop

    async def _try(self, user: str | None, allowed: bool) -> bool:
        if user is None:
            return True
        try:
            await self._gate.set_can_publish(self._room, user, allowed)
        except Exception:
            log.warning(
                "audio gate failed: room=%s user=%s allowed=%s",
                self._room,
                user,
                allowed,
                exc_info=True,
            )
            return False
        return True
