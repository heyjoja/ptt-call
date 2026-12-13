"""Each person's signal as the room sees it, from one bit and from silence (ADR 0032).

A client works its own signal out and reports one bit (1 good, 0 bad), only when it changes. Its heartbeat, the ping it
already sends, proves it is alive. The server turns missing heartbeats into medium and then bad, and tells the room
about a person only when their level changes, so a steady link costs the room nothing.
"""

from collections.abc import Mapping

BAD, MEDIUM, GOOD = 0, 1, 2
MEDIUM_AFTER, BAD_AFTER = 1.5, 2.5  # heartbeats of silence: one is late, two are missed


class Signals:
    def __init__(self, slack: Mapping[str, float]) -> None:
        self.beat = 5.0  # seconds between a client's heartbeats (PTT_SIGNAL_EVERY)
        self._slack = slack  # a slow link's extra patience, from its reported round trip (ADR 0031)
        self._bit: dict[str, int | None] = {}
        self._heard: dict[str, float] = {}
        self._told: dict[str, int] = {}  # what the room was last told about each person

    def heard(self, user: str, now: float) -> None:
        self._bit.setdefault(user, None)
        self._heard[user] = now

    def note(self, user: str, bit: int | None, now: float) -> None:
        self._bit[user] = bit
        self._heard[user] = now

    def forget(self, user: str) -> None:
        for table in (self._bit, self._heard, self._told):
            table.pop(user, None)

    def level(self, user: str, now: float) -> int | None:
        silent, extra = now - self._heard[user], self._slack.get(user, 0.0)
        if silent >= BAD_AFTER * self.beat + extra:
            return BAD
        if silent >= MEDIUM_AFTER * self.beat + extra:
            return MEDIUM
        bit = self._bit[user]
        return None if bit is None else GOOD if bit else BAD

    def levels(self, now: float) -> dict[str, int]:
        known = {user: self.level(user, now) for user in self._heard}
        return {user: level for user, level in known.items() if level is not None}

    def changes(self, now: float) -> dict[str, int]:
        """The levels that differ from what the room was last told; asking marks them as told."""
        changed = {
            u: lvl for u, lvl in self.levels(now).items() if self._told.get(u) != lvl
        }
        self._told.update(changed)
        return changed
