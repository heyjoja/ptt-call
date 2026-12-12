"""Registry of meetings. A meeting exists once created and is guarded by a creator token."""

import secrets

from ptt_call.audio_gate import RoomAudio
from ptt_call.livekit_gate import Audio
from ptt_call.room import Room


class Hub:
    def __init__(
        self, turn_limit: float, claim_limit: float = 7.0, beat_limit: float = 3.0
    ) -> None:
        self.turn_limit = turn_limit
        self.claim_limit = claim_limit
        self.beat_limit = beat_limit
        self.rooms: dict[str, Room] = {}
        self._tokens: dict[str, str] = {}
        self.audio: Audio | None = None  # set by the app when LiveKit is configured
        self.empty_limit = 120.0  # seconds an empty meeting lives before it is closed

    def create(self, now: float = 0.0) -> tuple[str, str]:
        """New meeting -> (code to share, secret creator token)."""
        code, token = secrets.token_urlsafe(6), secrets.token_urlsafe(16)
        room = self.rooms[code] = Room(
            self.turn_limit, self.claim_limit, self.beat_limit
        )
        room.idle_since = now  # nobody has joined yet: the countdown starts at creation
        if self.audio:
            room.audio = RoomAudio(self.audio.gate, code)
        self._tokens[code] = token
        return code, token

    def get(self, code: str) -> Room | None:
        room = self.rooms.get(code)
        return None if room is None or room.ended else room

    def is_creator(self, code: str, token: str) -> bool:
        known = self._tokens.get(code)
        return known is not None and secrets.compare_digest(known, token)

    async def tick(self, now: float) -> None:
        """Advance every floor, then close meetings that ended or stayed empty too long."""
        for code, room in list(self.rooms.items()):
            await room.tick(now)
            if room.ended or self._expired(room, now):
                await self._drop(code, room)

    def _expired(self, room: Room, now: float) -> bool:
        return room.idle_since is not None and now - room.idle_since >= self.empty_limit

    async def _drop(self, code: str, room: Room) -> None:
        self.rooms.pop(code, None)
        self._tokens.pop(code, None)
        await room.audio.end()
