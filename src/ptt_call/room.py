"""One call room: a Floor plus the connected members. Transport-agnostic."""

from ptt_call.floor import Event, Floor
from ptt_call.members import Members, Msg, Send
from ptt_call.roles import Roles

PRIVATE = {"denied", "forbidden"}  # delivered only to the user they are about


class Room:
    def __init__(
        self, turn_limit: float, claim_limit: float = 7.0, beat_limit: float = 3.0
    ) -> None:
        self.floor = Floor(turn_limit, claim_limit, beat_limit)
        self.members = Members()
        self.roles = Roles()
        self._actions = {
            "take": self.floor.take,
            "release": self.floor.release,
            "queue": self.floor.enqueue,
            "cancel": self.floor.leave,
            "beat": self.floor.beat,
        }

    async def join(self, user: str, send: Send, now: float) -> None:
        if user in self.members:
            raise ValueError("name already taken in this room")
        self.members[user] = send
        await self._broadcast([("joined", user)], now)

    async def leave(self, user: str, now: float) -> None:
        self.members.pop(user, None)
        self.roles.drop(user)
        await self._broadcast([("left", user), *self.floor.leave(user, now)], now)

    async def claim_main(self, user: str, now: float) -> None:
        """The server calls this after checking the creator token (ADR 0010)."""
        self.roles.set_main(user)
        await self._broadcast([("role", user)], now)

    async def appoint(self, actor: str, target: str, now: float) -> None:
        await self._broadcast(self.roles.appoint(actor, target, set(self.members)), now)

    async def revoke(self, actor: str, target: str, now: float) -> None:
        await self._broadcast(self.roles.revoke(actor, target), now)

    async def handle(self, user: str, action: str, now: float) -> None:
        await self._broadcast(self._actions[action](user, now), now)

    async def tick(self, now: float) -> None:
        await self._broadcast(self.floor.tick(now), now)

    def _snapshot(self, now: float) -> Msg:
        return {
            "holder": self.floor.holder,
            "pending": self.floor.pending,
            "queue": list(self.floor.queue),
            "remaining": self.floor.remaining(now),
            "members": sorted(self.members),
            "roles": dict(self.roles.by_user),
        }

    async def _broadcast(self, events: list[Event], now: float) -> None:
        for name, user in events:
            msg = {"type": name, "user": user, **self._snapshot(now)}
            targets = [user] if name in PRIVATE else list(self.members)
            await self.members.deliver(targets, msg)
