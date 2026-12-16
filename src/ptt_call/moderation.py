"""Moderator powers over a room: role check, then act, then broadcast (ADR 0010)."""

from collections.abc import Callable
from typing import TYPE_CHECKING, NamedTuple

from ptt_call.floor import Event

if TYPE_CHECKING:
    from ptt_call.hands import Hands
    from ptt_call.moderated_floor import ModeratedFloor
    from ptt_call.room import Room

Power = Callable[[str, "Command", float], list[Event]]


class Command(NamedTuple):
    name: str  # cut | give | move | remove | limits | stop_screen
    target: str = ""
    position: int = 0  # not `index`: that would shadow tuple.index
    turn: float | None = None
    claim: float | None = None
    on: bool = False  # duplex: open (True) or close (False) the microphones


class Moderation:
    def __init__(self, room: "Room") -> None:
        self.room = room
        self._powers: dict[str, Power] = {
            "cut": self._cut,
            "give": self._give,
            "move": self._move,
            "remove": self._remove,
            "limits": self._limits,
            "duplex": self._duplex,
            "board": self._board,
        }

    async def run(self, actor: str, cmd: Command, now: float) -> None:
        if not self.room.roles.is_moderator(actor):
            events = [("forbidden", actor)]
        elif cmd.name == "stop_screen":
            events = await self._stop_screen(cmd.target)
        else:
            events = self._powers[cmd.name](actor, cmd, now)
        await self.room.broadcast(events, now)

    async def _stop_screen(self, target: str) -> list[Event]:
        """End a person's shared screen (ADR 0070); they are told so."""
        if target not in self.room.members:
            return []
        return (
            [("screen_stopped", target)]
            if await self.room.audio.stop_screen(target)
            else []
        )

    def _cut(self, actor: str, cmd: Command, now: float) -> list[Event]:
        return self.room.floor.cut(now)

    def _give(self, actor: str, cmd: Command, now: float) -> list[Event]:
        if (
            self.room.duplex
            or cmd.target not in self.room.members
            or cmd.target == actor
        ):  # no floor to give; never queue someone absent; nobody gives it to themselves (ADR 0115)
            return []
        return self.room.floor.give(cmd.target, now)

    def _move(self, actor: str, cmd: Command, now: float) -> list[Event]:
        return self._queue().move(cmd.target, cmd.position)

    def _remove(self, actor: str, cmd: Command, now: float) -> list[Event]:
        return self._queue().remove(cmd.target)

    def _limits(self, actor: str, cmd: Command, now: float) -> list[Event]:
        self.room.floor.set_limits(cmd.turn, cmd.claim)
        return [("limits", actor)]

    def _queue(self) -> "Hands | ModeratedFloor":
        """What the moderator is ordering: raised hands in open mode, the floor queue otherwise."""
        return self.room.hands if self.room.duplex else self.room.floor

    def _duplex(self, actor: str, cmd: Command, now: float) -> list[Event]:
        self.room.duplex = cmd.on
        self.room.hands.clear()  # a new mode starts with no hands up
        cleared = self.room.floor.clear() if cmd.on else []
        return [*cleared, ("duplex", actor)]

    def _board(self, actor: str, cmd: Command, now: float) -> list[Event]:
        """Show or hide the whiteboard for everybody (ADR 0047); what was drawn stays."""
        self.room.board_on = cmd.on
        return [("board", actor)]

    async def end(self, actor: str, now: float) -> None:
        """Main moderator only: tell everyone; the hub then closes the room and forgets it."""
        if self.room.roles.by_user.get(actor) != "main":
            await self.room.broadcast([("forbidden", actor)], now)
            return
        self.room.ended = True  # first, so nobody can join while we announce it
        await self.room.broadcast([("ended", actor)], now)
