"""LiveKit credentials from the environment and listen-only access tokens (ADR 0011)."""

import os
from datetime import timedelta
from typing import NamedTuple, Self

from livekit import api


class AudioConfig(NamedTuple):
    url: str  # what browsers connect to, e.g. ws://localhost:7880 or wss://<project>.livekit.cloud
    key: str
    secret: str
    bitrate: int = 16_000  # Opus target for the speaker, bits per second (ADR 0015)

    @classmethod
    def from_env(cls) -> Self | None:
        names = ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")
        url, key, secret = (os.environ.get(name, "") for name in names)
        return cls(url, key, secret, _bitrate()) if url and key and secret else None


def _bitrate() -> int:
    raw = os.environ.get("PTT_AUDIO_BITRATE", "16000")
    if not raw.isdigit() or not 6_000 <= int(raw) <= 128_000:
        raise ValueError(
            f"PTT_AUDIO_BITRATE must be 6000-128000 bits per second, got {raw!r}"
        )
    return int(raw)


def mint_token(cfg: AudioConfig, room: str, user: str) -> str:
    """Everyone joins LiveKit listen-only; the server grants publishing to the speaker alone."""
    grants = api.VideoGrants(
        room_join=True,
        room=room,
        can_publish=False,
        can_subscribe=True,
        can_publish_data=False,
    )
    token = api.AccessToken(cfg.key, cfg.secret).with_identity(user).with_grants(grants)
    return token.with_ttl(timedelta(hours=1)).to_jwt()
