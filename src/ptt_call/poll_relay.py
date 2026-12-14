"""What a room does with poll messages: moderators run the poll, everybody votes, only counts are sent (ADR 0073)."""

import time
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ptt_call.room import Room


class PollRelay:
    def __init__(self, room: "Room") -> None:
        self._room = room

    async def act(self, user: str, data: dict[str, Any]) -> None:
        kind = data["type"]
        if kind == "poll_vote":
            await self._vote(user, data)
        elif kind == "poll_me":
            await self._you(user)
        elif not self._room.roles.is_moderator(user):
            await self._room.broadcast([("forbidden", user)], time.monotonic())
        elif self._run(kind, data):
            await self._room.broadcast([("poll", user)], time.monotonic())
        else:
            await self._room.members.deliver([user], {"type": "error"})

    def _run(self, kind: str, data: dict[str, Any]) -> bool:
        polls = self._room.polls
        if kind == "poll_open":
            return polls.open(
                data["question"], data["options"], data.get("allow_change", False)
            )
        return polls.close() if kind == "poll_close" else polls.hide()

    async def _vote(self, user: str, data: dict[str, Any]) -> None:
        result = self._room.polls.vote(user, data["option"], data["ballot"])
        if result == "ok":
            await self._room.broadcast(
                [("poll", user)], time.monotonic()
            )  # the new counts, to everybody
        await self._you(user, result)

    async def _you(self, user: str, result: str | None = None) -> None:
        """Only to that person: whether they have voted in the current poll, and how their vote went. Never what for."""
        polls = self._room.polls
        reply = {
            "type": "poll_you",
            "id": polls.poll_id(),
            "voted": polls.has_voted(user),
        }
        await self._room.members.deliver(
            [user], reply | ({"result": result} if result else {})
        )
