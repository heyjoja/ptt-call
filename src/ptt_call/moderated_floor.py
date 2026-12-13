"""Moderator powers over the floor (ADR 0010). Pure logic: who may use them is decided elsewhere."""

from ptt_call.floor import Event, Floor


class ModeratedFloor(Floor):
    def cut(self, now: float) -> list[Event]:
        """Take the floor from whoever has it (speaker or pending); the next in the queue is assigned."""
        user = self.holder or self.pending
        if user is None:
            return []
        return [("cut", user), *self._advance(now)]

    def clear(self) -> list[Event]:
        """Drop the speaker, any pending claim and the whole queue: open-microphone mode needs no floor (ADR 0028)."""
        user = self.holder or self.pending
        self.holder = self.pending = None
        self.queue.clear()
        return [("cut", user)] if user else []

    def give(self, user: str, now: float) -> list[Event]:
        """Put `user` first in the queue. Idle floor -> assigned now (they still must claim it)."""
        if user in (self.holder, self.pending):
            return []
        if user in self.queue:
            self.queue.remove(user)
        self.queue.insert(0, user)
        if self.holder is None and self.pending is None:
            return self._advance(now)
        return [("moved", user)]

    def move(self, user: str, index: int) -> list[Event]:
        if user not in self.queue:
            return []
        self.queue.remove(user)
        self.queue.insert(max(0, min(index, len(self.queue))), user)
        return [("moved", user)]

    def remove(self, user: str) -> list[Event]:
        if user not in self.queue:
            return []
        self.queue.remove(user)
        return [("dequeued", user)]

    def set_limits(self, turn_limit: float | None, claim_limit: float | None) -> None:
        """New limits apply to turns and claim windows that start from now on."""
        turn = self.turn_limit if turn_limit is None else turn_limit
        claim = self.claim_limit if claim_limit is None else claim_limit
        if turn <= 0 or claim <= 0:
            raise ValueError("limits must be positive")
        self.turn_limit, self.claim_limit = turn, claim
