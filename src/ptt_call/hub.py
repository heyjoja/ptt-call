"""Registry of meetings. A meeting exists once created and is guarded by a creator token."""

import asyncio
import logging
import secrets
from pathlib import Path

from ptt_call.archive import Archive, collect
from ptt_call.livekit_gate import Audio
from ptt_call.local_files import forget
from ptt_call.meeting_factory import build_room
from ptt_call.notes import Notes
from ptt_call.polls import Polls
from ptt_call.recording_livekit import LiveKitRecordings
from ptt_call.restore import restore_room
from ptt_call.room import Room
from ptt_call.store import MeetingStore
from ptt_call.store_types import About, Limits, NewMeeting, digest

log = logging.getLogger(__name__)


class Hub:
    def __init__(
        self, turn_limit: float, claim_limit: float = 7.0, beat_limit: float = 3.0
    ) -> None:
        self.turn_limit = turn_limit
        self.claim_limit = claim_limit
        self.beat_limit = beat_limit
        self.rooms: dict[str, Room] = {}
        self.creators: dict[str, str] = {}  # meeting code -> hash of its creator token
        self.data_dir: Path | None = (
            None  # where meetings are saved; None keeps them in memory only (ADR 0030)
        )
        self.audio: Audio | None = None  # set by the app when LiveKit is configured
        self.recordings: LiveKitRecordings | None = (
            None  # set by the app when audio and storage are configured (ADR 0084)
        )
        self.archive: Archive | None = (
            None  # keeps the pictures, whiteboard and notes of a meeting that ended (ADR 0086)
        )
        self.empty_limit = 120.0  # seconds an empty meeting lives before it is closed
        self.signal_every = 5.0  # seconds between heartbeats; the room judges silence in these units (ADR 0032)
        self.grace = 15.0  # seconds a dropped connection keeps its place (ADR 0017)
        self.tick_budget = (
            5.0  # seconds one room may spend in a tick before it is cut off
        )
        self._failing: set[str] = set()

    def _new_code(self) -> str:
        code = secrets.token_urlsafe(6)
        taken = self.rooms.keys() | (
            {p.name for p in self.data_dir.iterdir()}
            if self.data_dir and self.data_dir.is_dir()
            else set()
        )
        while code in taken:  # never overwrite a meeting, in memory or on disk
            code = secrets.token_urlsafe(6)
        return code

    def create(
        self,
        now: float = 0.0,
        turn_limit: float | None = None,
        claim_limit: float | None = None,
        about: About | None = None,
    ) -> tuple[str, str]:
        """New meeting -> (code to share, secret creator token)."""
        code, token = self._new_code(), secrets.token_urlsafe(16)
        limits = Limits(turn_limit or self.turn_limit, claim_limit or self.claim_limit)
        room = self.rooms[code] = build_room(self, code, limits)
        room.about = about or About()
        room.started = room.idle_since = (
            now  # nobody has joined yet: the countdown starts at creation
        )
        self.creators[code] = digest(token)
        if self.data_dir:
            room.store = store = MeetingStore.create(
                self.data_dir, NewMeeting(code, limits, digest(token), about or About())
            )
            room.polls = Polls(store.poll_store(), salt=code)
            room.notes = Notes(store.notes_store())
        return code, token

    def get(self, code: str) -> Room | None:
        room = self.rooms.get(code) or restore_room(
            self, code
        )  # a meeting that left memory comes back from disk
        return None if room is None or room.ended else room

    def is_creator(self, code: str, token: str) -> bool:
        known = self.creators.get(code)
        return known is not None and secrets.compare_digest(known, digest(token))

    async def tick(self, now: float) -> None:
        """Advance every room at once: a slow or failing room cannot hold up the others (ADR 0016)."""
        rooms = list(self.rooms.items())
        await asyncio.gather(
            *(self._tick_room(code, room, now) for code, room in rooms)
        )

    async def _tick_room(self, code: str, room: Room, now: float) -> None:
        try:
            async with asyncio.timeout(self.tick_budget):
                await room.tick(now)
                if room.ended or self._expired(room, now):
                    await self._drop(code, room, now)
        except Exception as error:  # noqa: BLE001 - one room's bug must not stop the others
            self._report(code, error)
        else:
            self._failing.discard(code)

    def _report(self, code: str, error: Exception) -> None:
        repeated = (
            code in self._failing
        )  # report a failing streak once, not every 0.5 s
        self._failing.add(code)
        level = logging.DEBUG if repeated else logging.ERROR
        log.log(
            level, "tick failed for meeting %s: %r", code, error, exc_info=not repeated
        )

    def _expired(self, room: Room, now: float) -> bool:
        return room.idle_since is not None and now - room.idle_since >= self.empty_limit

    async def _drop(self, code: str, room: Room, now: float) -> None:
        self.rooms.pop(code, None)
        self.creators.pop(code, None)
        self._failing.discard(code)
        uploads = (
            collect(code, room, now) if self.archive else None
        )  # read before the files are closed
        await room.audio.end()
        room.store.close()
        room.board.close()
        if self.archive and uploads is not None:
            # every file is safe in the storage: the local folder goes, unless the meeting was opened again meanwhile
            self.archive.keep(
                code, uploads, lambda: forget(self.data_dir, code, self.rooms)
            )
