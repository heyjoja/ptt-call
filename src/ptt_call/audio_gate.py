"""Server-side lock on who may publish audio: only the floor holder (ADR 0011)."""

import asyncio
import logging
import time

from ptt_call.audio_types import Gate, ParticipantGone

log = logging.getLogger(__name__)


class NullAudio:
    """Used when LiveKit is not configured: the floor works, there is just no sound."""

    async def follow(self, speaker: str | None) -> None:
        return None

    async def end(self) -> None:
        return None


class RoomAudio:
    call_timeout = (
        2.0  # seconds one LiveKit call may take (the SDK's own default is 10)
    )
    cooldown = 3.0  # after repeated LiveKit failures, leave it alone for this long
    trip_after = 2  # consecutive failures that open the breaker: a single hiccup must not cost a turn

    def __init__(self, gate: Gate, room: str) -> None:
        self._gate, self._room = gate, room
        self._speaker: str | None = None
        self._failing: tuple[str, bool] | None = None
        self._down_until = 0.0
        self._failures = 0

    async def follow(self, speaker: str | None) -> None:
        if speaker == self._speaker or self._cooling():
            return
        # Revoke first. Only move on once it worked: until then the old speaker may still be able to
        # publish, and both steps are retried after the cooldown.
        if await self._try(self._speaker, False) and await self._try(speaker, True):
            self._speaker = speaker

    def _cooling(self) -> bool:
        return time.monotonic() < self._down_until

    async def _try(self, user: str | None, allowed: bool) -> bool:
        if user is None:
            return True
        try:
            async with asyncio.timeout(self.call_timeout):
                await self._gate.set_can_publish(self._room, user, allowed)
        except ParticipantGone:
            self._failures = 0  # LiveKit answered, so it is healthy
            # a revoke has nothing left to do; a grant is retried on the next change
            return not allowed
        except Exception:  # noqa: BLE001 - audio problems must never break the floor
            self._failures += 1
            if self._failures >= self.trip_after:
                self._down_until = time.monotonic() + self.cooldown
            self._report(user, allowed)
            return False
        self._failures = 0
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
            async with asyncio.timeout(self.call_timeout):
                await self._gate.delete_room(self._room)
        except Exception as error:  # noqa: BLE001 - LiveKit expires empty rooms by itself anyway
            log.warning("could not close the LiveKit room %s: %r", self._room, error)
