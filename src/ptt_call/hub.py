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

    def create(self) -> tuple[str, str]:
        """New meeting -> (code to share, secret creator token)."""
        code, token = secrets.token_urlsafe(6), secrets.token_urlsafe(16)
        # shortcut: meetings live in memory forever; add expiry/cleanup in hardening
        room = self.rooms[code] = Room(
            self.turn_limit, self.claim_limit, self.beat_limit
        )
        if self.audio:
            room.audio = RoomAudio(self.audio.gate, code)
        self._tokens[code] = token
        return code, token

    def get(self, code: str) -> Room | None:
        return self.rooms.get(code)

    def is_creator(self, code: str, token: str) -> bool:
        known = self._tokens.get(code)
        return known is not None and secrets.compare_digest(known, token)

    async def tick(self, now: float) -> None:
        for room in list(self.rooms.values()):
            await room.tick(now)
