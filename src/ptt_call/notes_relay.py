"""What a room does with a note a person wrote: keep it, tell everybody else, tell the author it is saved (ADR 0074)."""

import time
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ptt_call.room import Room

GAP = 0.2  # seconds between two saves from one person: the page waits longer than this on its own


class NotesRelay:
    def __init__(self, room: "Room") -> None:
        self._room = room
        self._last: dict[str, float] = {}

    async def act(self, user: str, data: dict[str, Any]) -> None:
        now = time.monotonic()
        if now - self._last.get(user, -GAP) < GAP:
            return  # too fast: the next save carries everything anyway
        self._last[user] = now
        version = self._room.notes.set(user, data["html"])
        if version is None:
            await self._room.members.deliver([user], {"type": "error"})
            return
        shared = self._room.notes.current()
        others = [other for other in self._room.members if other != user]
        await self._room.members.deliver(others, {"type": "notes", **(shared or {})})
        await self._room.members.deliver(
            [user], {"type": "notes_saved", "version": version}
        )
