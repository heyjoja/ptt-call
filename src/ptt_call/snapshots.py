"""Pictures taken from the spotlight, kept in the meeting's own folder (ADR 0063)."""

import base64
import binascii
import time
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ptt_call.room import Room

JPEG = b"\xff\xd8\xff"  # how every JPEG starts: the page only ever sends one
MAX_BYTES = 1_500_000
MAX_FILES = 200  # per meeting: anybody with the link can send one
EVERY = 2.0  # seconds between two pictures from one person


class Snapshots:
    def __init__(self, folder: Path | None) -> None:
        self._folder = folder  # None: meetings are not saved, so neither are pictures
        self._last: dict[str, float] = {}

    def files(self) -> list[Path]:
        """The pictures taken so far, oldest first."""
        return sorted(self._folder.glob("*.jpg")) if self._folder else []

    def save(self, user: str, data: str, now: float) -> str | None:
        """The file name, or None when the picture was refused."""
        if self._folder is None or now - self._last.get(user, -EVERY) < EVERY:
            return None
        try:
            raw = base64.b64decode(data, validate=True)
        except (binascii.Error, ValueError):
            return None
        if not raw.startswith(JPEG) or len(raw) > MAX_BYTES:
            return None
        self._folder.mkdir(parents=True, exist_ok=True)
        if sum(1 for _ in self._folder.glob("*.jpg")) >= MAX_FILES:
            return None
        self._last[user] = now
        name = f"{time.strftime('%Y%m%d-%H%M%S')}-{time.monotonic_ns() % 10**6:06d}.jpg"  # never the person's name: it is only a file name
        (self._folder / name).write_bytes(raw)
        return name


async def announce(
    room: "Room", user: str, name: str | None, target: str | None
) -> None:
    """The sender hears how it went; when it was saved everybody hears who took it, and of whom."""
    if name is None:
        await room.members.deliver([user], {"type": "snapshot", "name": None})
        return
    of = (
        target if target in room.members else None
    )  # a name looked up among the members, never trusted
    msg = {"type": "snapshot", "name": name, "user": user, "of": of}
    await room.members.deliver(list(room.members), msg)
