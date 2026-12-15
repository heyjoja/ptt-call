"""Recording a call: a moderator starts it, one egress per microphone track, everybody is told (ADR 0084).

With push-to-talk a microphone track exists only while somebody holds the floor, so the room is looked at on every
tick while it records and each new track gets its own egress. Nothing is saved when it is off.
"""

import asyncio
import logging
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from ptt_call.room import Room

log = logging.getLogger(__name__)
CALL_TIMEOUT = 2.0  # seconds one LiveKit call may take


class RecordingGate(Protocol):
    async def audio_tracks(
        self, room: str
    ) -> dict[str, str]: ...  # microphone track id -> who publishes it

    async def start(self, room: str, track_id: str) -> str: ...  # -> egress id

    async def stop(self, egress_id: str) -> None: ...


class Recorder:
    def __init__(self, room: "Room") -> None:
        self._room = room
        self._gate: RecordingGate | None = None
        self._code = ""
        self.on = False
        self._tracks: set[str] = set()  # tracks already handled, recorded or not
        self._egress: list[str] = []

    def use(self, gate: RecordingGate | None, code: str) -> None:
        self._gate, self._code = gate, code

    @property
    def available(self) -> bool:
        return self._gate is not None

    async def act(self, user: str, on: bool, now: float) -> None:
        room = self._room
        if not self.available or not room.roles.is_moderator(user):
            await room.broadcast(
                [("forbidden", user)], now
            )  # only a moderator, and only with storage set up
        elif on != self.on:
            self.on = on
            if not on:
                await self._stop()
            await room.broadcast([("recording", user)], now)

    async def tick(self, now: float) -> None:
        if not (self.on and self._gate):
            return
        try:
            async with asyncio.timeout(CALL_TIMEOUT):
                tracks = await self._gate.audio_tracks(self._code)
        except Exception as error:  # noqa: BLE001 - recording must never break the meeting
            log.warning("could not list the microphones of %s: %r", self._code, error)
            return
        for track in tracks.keys() - self._tracks:
            await self._record(track)

    async def _record(self, track: str) -> None:
        self._tracks.add(
            track
        )  # shortcut: a track that fails is not retried; upgrade if egress turns out flaky
        try:
            async with asyncio.timeout(CALL_TIMEOUT):
                self._egress.append(await self._gate.start(self._code, track))  # type: ignore[union-attr]
        except Exception as error:  # noqa: BLE001 - recording must never break the meeting
            log.warning("could not record %s in %s: %r", track, self._code, error)

    async def _stop(self) -> None:
        ids, self._egress, self._tracks = self._egress, [], set()
        for egress in ids:
            try:
                async with asyncio.timeout(CALL_TIMEOUT):
                    await self._gate.stop(egress)  # type: ignore[union-attr]
            except Exception as error:  # noqa: BLE001 - an egress ends by itself when the track goes
                log.warning("could not stop recording %s: %r", egress, error)
