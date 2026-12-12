"""Shared fakes and constants for the audio tests."""

from typing import Any, ClassVar

from ptt_call.audio_config import AudioConfig

SECRET = "s" * 40  # HS256 wants a long key
CFG = AudioConfig(url="ws://localhost:7880", key="devkey", secret=SECRET)
NAMES = ("LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET")
CREDENTIALS = (CFG.url, CFG.key, CFG.secret)  # what goes into the environment


class FakeGate:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, bool]] = []
        self.deleted: list[str] = []
        self.fail = False

    async def set_can_publish(self, room: str, identity: str, allowed: bool) -> None:
        if self.fail:
            raise RuntimeError("livekit is down")
        self.calls.append((room, identity, allowed))

    async def delete_room(self, room: str) -> None:
        if self.fail:
            raise RuntimeError("livekit is down")
        self.deleted.append(room)

    async def close(self) -> None:
        pass


class FakeRoomService:
    def __init__(self) -> None:
        self.requests: list[Any] = []
        self.deletions: list[Any] = []

    async def update_participant(self, request: Any) -> None:
        self.requests.append(request)

    async def delete_room(self, request: Any) -> None:
        self.deletions.append(request)


class FakeAPI:
    created: ClassVar[list["FakeAPI"]] = []

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.room, self.closed = FakeRoomService(), False
        FakeAPI.created.append(self)

    async def aclose(self) -> None:
        self.closed = True
