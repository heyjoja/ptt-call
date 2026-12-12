"""Shared fakes and constants for the audio tests."""

from ptt_call.audio_config import AudioConfig

SECRET = "s" * 40  # HS256 wants a long key
CFG = AudioConfig(url="ws://localhost:7880", key="devkey", secret=SECRET)
NAMES = ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")


class FakeGate:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, bool]] = []
        self.fail = False

    async def set_can_publish(self, room: str, identity: str, allowed: bool) -> None:
        if self.fail:
            raise RuntimeError("livekit is down")
        self.calls.append((room, identity, allowed))

    async def close(self) -> None:
        pass
