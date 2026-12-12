"""LiveKit credentials from the environment and listen-only access tokens (ADR 0011)."""

import os
from datetime import timedelta
from typing import NamedTuple, Self

from livekit import api


class AudioConfig(NamedTuple):
    url: str  # what browsers connect to, e.g. ws://localhost:7880 or wss://<project>.livekit.cloud
    key: str
    secret: str

    @classmethod
    def from_env(cls) -> Self | None:
        names = ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")
        values = [os.environ.get(name, "") for name in names]
        return cls(*values) if all(values) else None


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
