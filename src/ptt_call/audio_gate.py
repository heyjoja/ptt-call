"""Server-side lock on who may publish audio: only the floor holder (ADR 0011)."""

import logging

from ptt_call.audio_types import Gate

log = logging.getLogger(__name__)


class NullAudio:
    """Used when LiveKit is not configured: the floor works, there is just no sound."""

    async def follow(self, speaker: str | None) -> None:
        return None

    async def end(self) -> None:
        return None


class RoomAudio:
    def __init__(self, gate: Gate, room: str) -> None:
        self._gate, self._room = gate, room
        self._speaker: str | None = None
        self._failing: tuple[str, bool] | None = None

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
        except Exception:  # noqa: BLE001 - audio problems must never break the floor
            self._report(user, allowed)
            return False
        self._failing = None
        return True

    def _report(self, user: str, allowed: bool) -> None:
        # The room ticker retries every 0.5 s: report a failing streak once, not every time.
        repeated = self._failing == (user, allowed)
        self._failing = (user, allowed)
        level = logging.DEBUG if repeated else logging.WARNING
        log.log(
            level,
            "audio gate failed: room=%s user=%s allowed=%s",
            self._room,
            user,
            allowed,
            exc_info=not repeated,
        )

    async def end(self) -> None:
        """Close the meeting's room in LiveKit, kicking anyone still in it (ADR 0014)."""
        try:
            await self._gate.delete_room(self._room)
        except Exception as error:  # noqa: BLE001 - LiveKit expires empty rooms by itself anyway
            log.warning("could not close the LiveKit room %s: %s", self._room, error)
