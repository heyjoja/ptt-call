"""Moderator powers over a room: role check, then act, then broadcast (ADR 0010)."""

from collections.abc import Callable
from typing import TYPE_CHECKING, NamedTuple

from ptt_call.floor import Event

if TYPE_CHECKING:
    from ptt_call.room import Room

Power = Callable[[str, "Command", float], list[Event]]


class Command(NamedTuple):
    name: str  # cut | give | move | remove | limits
    target: str = ""
    position: int = 0  # not `index`: that would shadow tuple.index
    turn: float | None = None
    claim: float | None = None


class Moderation:
    def __init__(self, room: "Room") -> None:
        self.room = room
        self._powers: dict[str, Power] = {
            "cut": self._cut,
            "give": self._give,
            "move": self._move,
            "remove": self._remove,
            "limits": self._limits,
        }

    async def run(self, actor: str, cmd: Command, now: float) -> None:
        if not self.room.roles.is_moderator(actor):
            events = [("forbidden", actor)]
        else:
            events = self._powers[cmd.name](actor, cmd, now)
        await self.room.broadcast(events, now)

    def _cut(self, actor: str, cmd: Command, now: float) -> list[Event]:
        return self.room.floor.cut(now)

    def _give(self, actor: str, cmd: Command, now: float) -> list[Event]:
        if cmd.target not in self.room.members:  # never queue someone who is not here
            return []
        return self.room.floor.give(cmd.target, now)

    def _move(self, actor: str, cmd: Command, now: float) -> list[Event]:
        return self.room.floor.move(cmd.target, cmd.position)

    def _remove(self, actor: str, cmd: Command, now: float) -> list[Event]:
        return self.room.floor.remove(cmd.target)

    def _limits(self, actor: str, cmd: Command, now: float) -> list[Event]:
        self.room.floor.set_limits(cmd.turn, cmd.claim)
        return [("limits", actor)]

    async def end(self, actor: str, now: float) -> None:
        """Main moderator only: tell everyone; the hub then closes the room and forgets it."""
        if self.room.roles.by_user.get(actor) != "main":
            await self.room.broadcast([("forbidden", actor)], now)
            return
        self.room.ended = True  # first, so nobody can join while we announce it
        await self.room.broadcast([("ended", actor)], now)
