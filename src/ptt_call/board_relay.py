"""What a room does with whiteboard messages: store, erase, and tell the right people (ADR 0044)."""

import time
from typing import TYPE_CHECKING, Any

from ptt_call.whiteboard import Draft

if TYPE_CHECKING:
    from ptt_call.room import Room

LIVE = {
    "wb_pts": ("points", "color", "width"),
    "cursor": ("x", "y"),
}  # relayed to the others, never stored
GAP = 0.025  # seconds: a person's live pieces and mouse are sent at most this often


class BoardRelay:
    def __init__(self, room: "Room") -> None:
        self._room = room
        self._seen: dict[tuple[str, str], float] = {}

    def forget(self, user: str) -> None:
        for kind in LIVE:
            self._seen.pop((user, kind), None)

    async def act(self, user: str, data: dict[str, Any]) -> None:
        kind = data["type"]
        if not self._room.board_on:
            return  # the board is hidden: nothing is drawn or shown (ADR 0047)
        if kind in LIVE:
            await self._live(user, data)
        elif kind == "wb_stroke":
            await self._stroke(user, data)
        elif kind == "wb_move":
            await self._move(user, data)
        elif kind == "wb_erase":
            await self._erase(data["id"])
        else:
            await self._undo(user)

    async def _live(self, user: str, data: dict[str, Any]) -> None:
        now, key = time.monotonic(), (user, data["type"])
        if now - self._seen.get(key, -GAP) < GAP:
            return  # too fast: the finished stroke carries every point anyway
        self._seen[key] = now
        msg = {"type": data["type"], "user": user}
        msg.update({key: data[key] for key in LIVE[data["type"]]})
        others = [u for u in self._room.members if u != user]
        await self._room.members.deliver(others, msg)

    async def _stroke(self, user: str, data: dict[str, Any]) -> None:
        draft = Draft(
            data["color"],
            data["width"],
            tuple(data["points"]),
            data.get("kind", 0),
            data.get("words", ""),
        )
        stroke = self._room.board.add(user, draft)
        if stroke is None:
            await self._room.members.deliver([user], {"type": "wb_full"})
        else:
            await self._all({"type": "wb_stroke", "stroke": stroke})

    async def _move(self, user: str, data: dict[str, Any]) -> None:
        """Slide a shape or a text for everybody; a refusal tells only the sender where it really is (ADR 0083)."""
        moved = self._room.board.move(data["id"], data["dx"], data["dy"])
        if moved is not None:
            await self._all(
                {"type": "wb_move", "id": moved.id, "points": list(moved.points)}
            )
        elif (now := self._room.board.get(data["id"])) is not None:
            await self._room.members.deliver(
                [user], {"type": "wb_move", "id": now.id, "points": list(now.points)}
            )

    async def _erase(self, stroke_id: int) -> None:
        if self._room.board.erase(stroke_id):
            await self._all({"type": "wb_erase", "id": stroke_id})

    async def _undo(self, user: str) -> None:
        if (stroke_id := self._room.board.undo(user)) is not None:
            await self._all({"type": "wb_erase", "id": stroke_id})

    async def _all(self, msg: dict[str, Any]) -> None:
        await self._room.members.deliver(list(self._room.members), msg)
