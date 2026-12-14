"""One call room: a Floor plus the connected members. Transport-agnostic."""

from ptt_call.agent_calls import AgentCalls
from ptt_call.audio_types import Follower
from ptt_call.board_relay import BoardRelay
from ptt_call.floor import Event
from ptt_call.hands import Hands
from ptt_call.links import Links
from ptt_call.members import Members, Msg, Send
from ptt_call.moderated_floor import ModeratedFloor
from ptt_call.moderation import Moderation
from ptt_call.notes import Notes
from ptt_call.notes_relay import NotesRelay
from ptt_call.null_audio import NullAudio
from ptt_call.null_store import NullStore
from ptt_call.poll_relay import PollRelay
from ptt_call.polls import Polls
from ptt_call.roles import Roles
from ptt_call.sessions import Sessions
from ptt_call.signals import Signals
from ptt_call.snapshots import Snapshots
from ptt_call.store_types import About, Saved, Store
from ptt_call.whiteboard import Whiteboard

FLOOR_ACTIONS = {  # what each client action calls on the floor
    "take": "take",
    "release": "release",
    "queue": "enqueue",
    "cancel": "leave",
    "beat": "beat",
}
GUESTS_EVERY = 3.0  # seconds between looks at which voice agents are alive
PRIVATE = {"denied", "forbidden"}  # delivered only to the user they are about


class Room:
    def __init__(
        self, turn_limit: float, claim_limit: float = 7.0, beat_limit: float = 3.0
    ) -> None:
        self.floor = ModeratedFloor(turn_limit, claim_limit, beat_limit)
        self.members = Members()
        self.roles = Roles()
        self.links = Links(self.floor)  # each person's measured connection (ADR 0031)
        self.signals = Signals(
            self.floor.slack
        )  # how good each person's link is (ADR 0032)
        self.hands = Hands()  # raised hands in open-microphone mode (ADR 0028)
        self.board = (
            Whiteboard()
        )  # the shared drawing; saved when there is a data folder (ADR 0044)
        self.relay = BoardRelay(self)
        self.about = (
            About()
        )  # the title and the agenda, set when the meeting is created (ADR 0080)
        self.polls = (
            Polls()
        )  # saved with the meeting once it has a data folder (ADR 0073)
        self.poll_relay = PollRelay(self)
        self.notes = (
            Notes()
        )  # saved with the meeting once it has a data folder (ADR 0074)
        self.notes_relay = NotesRelay(self)
        self.agent_calls = AgentCalls(self)
        self.snapshots = Snapshots(
            None
        )  # a folder once the meeting is saved (ADR 0063)
        self.mod = Moderation(self)
        self.sessions = Sessions(self)
        self.grace = 15.0  # seconds a dropped connection keeps its place (ADR 0017)
        self.audio: Follower = NullAudio()
        self.store: Store = NullStore()  # what survives a restart (ADR 0030)
        self.reserved: tuple[
            str, ...
        ] = ()  # names nobody may join under: the voice agents of this meeting
        self._guests_due = 0.0
        self.guests: tuple[
            str, ...
        ] = ()  # voice agents invited to the meeting: listed, but not people (ADR 0052)
        self.board_on = (
            False  # the whiteboard is shown; a moderator turns it on (ADR 0047)
        )
        self.duplex = False  # open microphones, no floor (ADR 0028)
        self.ended = False  # the main moderator ended the meeting (ADR 0014)
        self.idle_since: float | None = None  # when the last person left
        self.started = 0.0  # when the call began: the clock the page shows (ADR 0059)

    async def join(self, user: str, send: Send, now: float) -> None:
        if user in self.members or user in self.reserved:
            raise ValueError("name already taken in this room")
        self.members[user] = send
        self.signals.heard(user, now)
        self.idle_since = None
        await self.broadcast([("joined", user)], now)

    async def leave(self, user: str, now: float) -> None:
        self.members.pop(user, None)
        self.roles.drop(user)
        self.sessions.forget(user)
        self.hands.remove(user)
        self.links.forget(user)
        self.signals.forget(user)
        self.relay.forget(user)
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
        if self.duplex:
            events = self.hands.act(user, action)
        else:
            events = getattr(self.floor, FLOOR_ACTIONS[action])(user, now)
        await self.broadcast(events, now)

    async def tick(self, now: float) -> None:
        await self.sessions.expire(now)
        if changes := self.signals.changes(
            now
        ):  # one tiny message, and only when somebody's level changed
            await self.members.deliver(
                list(self.members), {"type": "signal", "levels": changes}
            )
        await self._refresh_guests(now)
        await self.broadcast(self.floor.tick(now), now)

    async def _refresh_guests(self, now: float) -> None:
        """List a voice agent only while it is really there and alive, never just because it was invited (ADR 0054)."""
        if not self.reserved or now < self._guests_due:
            return
        self._guests_due = now + GUESTS_EVERY
        alive = await self.audio.agents()
        guests = (
            tuple(sorted(alive & set(self.reserved)))
            if alive is not None
            else self.guests
        )
        if guests != self.guests:
            self.guests = guests
            await self.broadcast([("guests", "")], now)

    def _snapshot(self, now: float) -> Msg:
        return {
            "holder": self.floor.holder,
            "pending": self.floor.pending,
            "queue": self.hands.order if self.duplex else list(self.floor.queue),
            "remaining": self.floor.remaining(now),
            "members": sorted(self.members),
            "roles": dict(self.roles.by_user),
            "limits": {"turn": self.floor.turn_limit, "claim": self.floor.claim_limit},
            "duplex": self.duplex,
            "elapsed": max(0.0, now - self.started),
            "board": self.board_on,
            "title": self.about.title,
            "agenda": list(self.about.agenda),
            "poll": self.polls.public(),  # the counts only: never who voted for what (ADR 0073)
            "guests": list(self.guests),
            "reserved": list(
                self.reserved
            ),  # a voice agent can be called here (ADR 0057)
        }

    async def broadcast(self, events: list[Event], now: float) -> None:
        for name, user in events:
            if name in (
                "joined",
                "resumed",
            ):  # a new LiveKit connection has lost any permission it had
                self.audio.forget(user)
        await self.audio.follow(
            self.floor.holder
        )  # permission first, then tell the clients
        await self.audio.open_to(
            frozenset(self.members) if self.duplex else frozenset()
        )
        for name, user in events:
            if (
                name == "role"
            ):  # a voice agent reads each person's role from LiveKit (ADR 0053)
                await self.audio.tag(user, self.roles.by_user.get(user, "participant"))
        if events:
            saved = Saved(
                self.duplex, self.ended, tuple(self.hands.order), self.board_on
            )
            self.store.record(events, saved, self.roles.by_user)
        for name, user in events:
            msg = {"type": name, "user": user, **self._snapshot(now)}
            targets = [user] if name in PRIVATE else list(self.members)
            await self.members.deliver(targets, msg)
