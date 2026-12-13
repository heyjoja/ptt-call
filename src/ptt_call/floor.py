"""Floor control: one speaker at a time per room (ADR 0001, 0006). Pure logic, no I/O.

States: idle -> pending(user, claim window) -> holder(user, turn limit) -> idle/next.
The queue has priority: while anyone is pending or holding, pressing PTT is denied.
"""

Event = tuple[str, str]


class Floor:
    def __init__(
        self, turn_limit: float, claim_limit: float = 7.0, beat_limit: float = 3.0
    ) -> None:
        if min(turn_limit, claim_limit, beat_limit) <= 0:
            raise ValueError("limits must be positive")
        self.turn_limit = turn_limit
        self.claim_limit = claim_limit
        self.beat_limit = beat_limit  # holder must beat at least this often (ADR 0008)
        self.holder: str | None = None
        self.pending: str | None = None  # assigned from the queue, must claim in time
        self.queue: list[str] = []
        self.slack: dict[
            str, float
        ] = {}  # per person: extra patience for a slow link (ADR 0031)
        self._deadline = 0.0
        self._beat = 0.0

    def take(self, user: str, now: float) -> list[Event]:
        """PTT key down: only the holder, the pending user, or anyone on an idle floor."""
        if user == self.holder:
            return []
        if user == self.pending or (self.holder is None and self.pending is None):
            self.holder, self.pending = user, None
            self._deadline = now + self.turn_limit
            self._beat = now
            return [("granted", user)]
        return [("denied", user)]

    def enqueue(self, user: str, now: float) -> list[Event]:
        """'Request the floor' button."""
        if user in (self.holder, self.pending) or user in self.queue:
            return []
        self.queue.append(user)
        if self.holder is None and self.pending is None:
            return self._advance(now)
        return [("queued", user)]

    def release(self, user: str, now: float) -> list[Event]:
        """PTT key up: ends the holder's turn. Ignored for everyone else."""
        if user != self.holder:
            return []
        return [("released", user), *self._advance(now)]

    def leave(self, user: str, now: float) -> list[Event]:
        """Cancel/disconnect: drop out of the queue, the pending slot, or the turn."""
        if user in self.queue:
            self.queue.remove(user)
            return [("dequeued", user)]
        if user == self.pending:
            return [("dequeued", user), *self._advance(now)]
        return self.release(user, now)

    def beat(self, user: str, now: float) -> list[Event]:
        """Heartbeat while PTT is held. Proves the holder is still there; no events."""
        if user == self.holder:
            self._beat = now
        return []

    def tick(self, now: float) -> list[Event]:
        user, name = self.holder or self.pending, self._timeout(now)
        if user is None or name is None:
            return []
        return [(name, user), *self._advance(now)]

    def remaining(self, now: float) -> float | None:
        if self.holder is None and self.pending is None:
            return None
        return max(0.0, self._deadline - now)

    def _timeout(self, now: float) -> str | None:
        if self.holder is None:
            return "skipped" if self.pending and now >= self._deadline else None
        if now >= self._deadline:
            return "expired"
        limit = self.beat_limit + self.slack.get(self.holder, 0.0)
        return "lost" if now - self._beat >= limit else None

    def _advance(self, now: float) -> list[Event]:
        self.holder = self.pending = None
        if not self.queue:
            return []
        self.pending = self.queue.pop(0)
        self._deadline = now + self.claim_limit + self.slack.get(self.pending, 0.0)
        return [("assigned", self.pending)]
