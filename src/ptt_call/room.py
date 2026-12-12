"""One call room: a Floor plus the connected members. Transport-agnostic."""

from ptt_call.audio_gate import NullAudio
from ptt_call.audio_types import Follower
from ptt_call.floor import Event
from ptt_call.members import Members, Msg, Send
from ptt_call.moderated_floor import ModeratedFloor
from ptt_call.moderation import Moderation
from ptt_call.roles import Roles
from ptt_call.sessions import Sessions

PRIVATE = {"denied", "forbidden"}  # delivered only to the user they are about


class Room:
    def __init__(
        self, turn_limit: float, claim_limit: float = 7.0, beat_limit: float = 3.0
    ) -> None:
        self.floor = ModeratedFloor(turn_limit, claim_limit, beat_limit)
        self.members = Members()
        self.roles = Roles()
        self.mod = Moderation(self)
        self.sessions = Sessions(self)
        self.grace = 15.0  # seconds a dropped connection keeps its place (ADR 0017)
        self.audio: Follower = NullAudio()
        self.ended = False  # the main moderator ended the meeting (ADR 0014)
        # when the last person left; None while someone is in
        self.idle_since: float | None = None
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
        self.idle_since = None
        await self.broadcast([("joined", user)], now)

    async def leave(self, user: str, now: float) -> None:
        self.members.pop(user, None)
        self.roles.drop(user)
        self.sessions.forget(user)
        if not self.members:
            self.idle_since = now
        await self.broadcast([("left", user), *self.floor.leave(user, now)], now)

    async def claim_main(self, user: str, now: float) -> None:
        """The server calls this after checking the creator token (ADR 0010)."""
        self.roles.set_main(user)
        await self.broadcast([("role", user)], now)

    async def appoint(self, actor: str, target: str, now: float) -> None:
        await self.broadcast(self.roles.appoint(actor, target, set(self.members)), now)

    async def revoke(self, actor: str, target: str, now: float) -> None:
        await self.broadcast(self.roles.revoke(actor, target), now)

    async def handle(self, user: str, action: str, now: float) -> None:
        await self.broadcast(self._actions[action](user, now), now)

    async def tick(self, now: float) -> None:
        await self.sessions.expire(now)
        await self.broadcast(self.floor.tick(now), now)

    def _snapshot(self, now: float) -> Msg:
        return {
            "holder": self.floor.holder,
            "pending": self.floor.pending,
            "queue": list(self.floor.queue),
            "remaining": self.floor.remaining(now),
            "members": sorted(self.members),
            "roles": dict(self.roles.by_user),
            "limits": {"turn": self.floor.turn_limit, "claim": self.floor.claim_limit},
        }

    async def broadcast(self, events: list[Event], now: float) -> None:
        await self.audio.follow(
            self.floor.holder
        )  # permission first, then tell the clients
        for name, user in events:
            msg = {"type": name, "user": user, **self._snapshot(now)}
            targets = [user] if name in PRIVATE else list(self.members)
            await self.members.deliver(targets, msg)
