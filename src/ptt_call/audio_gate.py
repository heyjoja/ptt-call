"""Server-side lock on who may publish audio: only the floor holder (ADR 0011)."""

import asyncio
import logging
import time
from collections.abc import Coroutine
from collections.abc import Set as AbstractSet
from typing import Any

from ptt_call.audio_types import Gate, ParticipantGone

log = logging.getLogger(__name__)


class RoomAudio:
    call_timeout = (
        2.0  # seconds one LiveKit call may take (the SDK's own default is 10)
    )
    cooldown = 3.0  # after repeated LiveKit failures, leave it alone for this long
    beat_timeout = (
        15.0  # seconds without a new heartbeat before a voice agent is taken for hung
    )
    trip_after = 2  # consecutive failures that open the breaker: a single hiccup must not cost a turn

    def __init__(self, gate: Gate, room: str) -> None:
        self._gate, self._room = gate, room
        self._speaker: str | None = None
        self._opened: set[str] = set()  # who may publish in open-microphone mode
        self._failing: tuple[str, bool] | None = None
        self._down_until = 0.0
        self._failures = 0
        self._beats: dict[
            str, tuple[str, float]
        ] = {}  # agent -> (last heartbeat, when it changed)

    async def follow(self, speaker: str | None) -> None:
        if speaker == self._speaker or self._cooling():
            return
        # Revoke first. Only move on once it worked: until then the old speaker may still be able to
        # publish, and both steps are retried after the cooldown.
        if await self._try(self._speaker, False) and await self._try(speaker, True):
            self._speaker = speaker

    async def open_to(self, users: frozenset[str]) -> None:
        """Open-microphone mode: everyone in `users` may publish (ADR 0028). Revokes first, like `follow`."""
        self._opened -= await self._apply(self._opened - users, False)
        self._opened |= await self._apply(users - self._opened, True)

    async def _apply(self, users: AbstractSet[str], allowed: bool) -> set[str]:
        done: set[str] = set()
        for user in users:
            if self._cooling():
                break
            if await self._try(user, allowed):
                done.add(user)
        return done

    def _cooling(self) -> bool:
        return time.monotonic() < self._down_until

    async def _try(self, user: str | None, allowed: bool) -> bool:
        if user is None:
            return True
        try:
            async with asyncio.timeout(self.call_timeout):
                await self._gate.set_can_publish(self._room, user, allowed)
        except ParticipantGone:
            self._failures = 0  # LiveKit answered, so it is healthy
            # a revoke has nothing left to do; a grant is retried on the next change
            return not allowed
        except Exception:  # noqa: BLE001 - audio problems must never break the floor
            self._failures += 1
            if self._failures >= self.trip_after:
                self._down_until = time.monotonic() + self.cooldown
            self._report(user, allowed)
            return False
        self._failures = 0
        self._failing = None
        return True

    def _report(self, user: str, allowed: bool) -> None:
        # The room ticker retries every 0.5 s: report a failing streak once, not every time.
        repeated = self._failing == (user, allowed)
        self._failing = (user, allowed)
        level = logging.DEBUG if repeated else logging.WARNING
        log.log(
            level,
            "audio gate failed: room=%s user=%s allowed=%s",
            self._room,
            user,
            allowed,
            exc_info=not repeated,
        )

    async def tag(self, user: str, role: str) -> None:
        """Tell LiveKit the person's role (ADR 0053). Best effort: the token already carried the role they joined with."""
        try:
            async with asyncio.timeout(self.call_timeout):
                await self._gate.set_role(self._room, user, role)
        except ParticipantGone:
            return  # not connected to LiveKit yet: their token will carry the role
        except Exception as error:  # noqa: BLE001 - a role label must never break the meeting
            log.warning("could not tag %s as %s: %r", user, role, error)

    def forget(self, user: str) -> None:
        """A person came back with a new LiveKit connection, which starts without the right to publish: the
        permission this meeting remembers giving them no longer holds, so it is given again on the next change."""
        self._opened.discard(user)
        if self._speaker == user:
            self._speaker = None

    async def stop_screen(self, user: str) -> bool:
        """End a person's shared screen (ADR 0070); they keep the right to speak if they had it, and may share again."""
        may_speak = user == self._speaker or user in self._opened
        try:
            async with asyncio.timeout(
                self.call_timeout * 4
            ):  # the gate waits a moment before giving the screen back
                await self._gate.stop_screen(self._room, user, may_speak)
        except Exception as error:  # noqa: BLE001 - a moderator's action must never break the meeting
            log.warning(
                "could not stop the screen of %s in %s: %r", user, self._room, error
            )
            return False
        return True

    async def invoke(self, name: str, command: str) -> bool:
        """Call the voice agent for one command (ADR 0057). False when LiveKit would not take it."""
        return await self._best_effort(
            self._gate.invoke_agent(self._room, name, command), "call the agent"
        )

    async def silence(self) -> bool:
        """Cut the voice agent off: it leaves the room."""
        return await self._best_effort(
            self._gate.stop_agents(self._room), "silence the agent"
        )

    async def _best_effort(self, call: Coroutine[Any, Any, None], what: str) -> bool:
        try:
            async with asyncio.timeout(self.call_timeout):
                await call
        except Exception as error:  # noqa: BLE001 - the agent must never break the meeting
            log.warning("could not %s in %s: %r", what, self._room, error)
            return False
        return True

    async def agents(self) -> frozenset[str] | None:
        """Voice agents that are really working: present in LiveKit and still sending their heartbeat (ADR 0054).

        None means LiveKit could not be asked: keep what was known. Changes are timed on this clock, so no two
        clocks have to agree.
        """
        try:
            async with asyncio.timeout(self.call_timeout):
                seen = await self._gate.list_agents(self._room)
        except Exception as error:  # noqa: BLE001 - a list of guests must never break the meeting
            log.warning("could not list the voice agents of %s: %r", self._room, error)
            return None
        now = time.monotonic()
        self._beats = {
            name: (
                beat,
                now
                if beat != self._beats.get(name, ("", 0.0))[0]
                else self._beats[name][1],
            )
            for name, beat in seen.items()
            if beat
        }
        return frozenset(
            n for n, (_, at) in self._beats.items() if now - at < self.beat_timeout
        )

    async def end(self) -> None:
        """Close the meeting's room in LiveKit, kicking anyone still in it (ADR 0014)."""
        try:
            async with asyncio.timeout(self.call_timeout):
                await self._gate.delete_room(self._room)
        except Exception as error:  # noqa: BLE001 - LiveKit expires empty rooms by itself anyway
            log.warning("could not close the LiveKit room %s: %r", self._room, error)
