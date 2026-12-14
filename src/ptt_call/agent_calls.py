"""Calling the voice agent: one call, one action, one answer (ADR 0057).

The agent is not in the call. A moderator's "Aimee, <command>" is recognised on their own device and arrives here as the
command text; the room checks it and sends the agent in with that one command, so it costs minutes only while it answers.
"""

import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ptt_call.room import Room

GAP = 8.0  # seconds between two calls in one meeting
MAX_CALLS = 30  # a meeting can call her this many times: every answer costs tokens and voice minutes (ADR 0067)


class AgentCalls:
    def __init__(self, room: "Room") -> None:
        self._room = room
        self._after = 0.0  # no new call before this moment
        self._calls = 0

    async def handle(self, user: str, kind: str, text: str) -> None:
        room, now = self._room, time.monotonic()
        if not room.reserved:
            return  # no voice agent is set up for this meeting
        if not room.roles.is_moderator(user):
            await room.broadcast([("forbidden", user)], now)  # only moderators call her
        elif kind == "aimee_stop":
            await room.audio.silence()
        else:
            await self._call(user, text.strip(), now)

    async def _call(self, user: str, command: str, now: float) -> None:
        if not command or room_busy(self._room) or now < self._after:
            return  # nothing to do, she is still answering, or it is too soon
        if self._calls >= MAX_CALLS:
            return  # the budget of this meeting is spent
        self._after = now + GAP
        if await self._room.audio.invoke(self._room.reserved[0], command):
            self._calls += 1
            await self._room.broadcast([("aimee", user)], now)


def room_busy(room: "Room") -> bool:
    return bool(room.guests)  # an agent that is alive in the room is answering
