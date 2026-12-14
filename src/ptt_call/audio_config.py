"""LiveKit credentials from the environment and listen-only access tokens (ADR 0011)."""

import os
from datetime import timedelta
from typing import NamedTuple, Self

from livekit import api

from ptt_call.protocol import Member


class AudioConfig(NamedTuple):
    url: str  # what browsers connect to, e.g. ws://localhost:7880 or wss://<project>.livekit.cloud
    key: str
    secret: str
    bitrate: int = 16_000  # Opus target for the speaker, bits per second (ADR 0015)
    agent: str = ""  # name of a LiveKit voice agent that joins every new meeting; empty = none (ADR 0052)

    @classmethod
    def from_env(cls) -> Self | None:
        names = ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")
        url, key, secret = (os.environ.get(name, "") for name in names)
        agent = os.environ.get("PTT_AGENT", "").strip()
        return (
            cls(url, key, secret, _bitrate(), agent) if url and key and secret else None
        )


def _bitrate() -> int:
    raw = os.environ.get("PTT_AUDIO_BITRATE", "16000")
    if not raw.isdigit() or not 6_000 <= int(raw) <= 128_000:
        raise ValueError(
            f"PTT_AUDIO_BITRATE must be 6000-128000 bits per second, got {raw!r}"
        )
    return int(raw)


def mint_token(cfg: AudioConfig, who: Member, role: str = "participant") -> str:
    """Everyone joins LiveKit able to show a camera or a screen but not to speak; the server grants the microphone to the speaker alone."""
    grants = api.VideoGrants(
        room_join=True,
        room=who.room,
        can_publish=True,
        can_publish_sources=[
            "camera",
            "screen_share",
        ],  # the microphone comes with the floor (ADR 0061, 0069)
        can_subscribe=True,
        can_publish_data=False,
    )
    token = (
        api.AccessToken(cfg.key, cfg.secret)
        .with_identity(who.user)
        .with_grants(grants)
        .with_attributes(
            {"role": role}
        )  # a voice agent reads it to know who is a moderator (ADR 0053)
    )
    return token.with_ttl(timedelta(hours=1)).to_jwt()
