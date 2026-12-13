"""Raised hands: in open-microphone mode "request the floor" only says "I want to speak" (ADR 0028)."""

from ptt_call.floor import Event


class Hands:
    def __init__(self) -> None:
        self.order: list[str] = []

    def act(self, user: str, action: str) -> list[Event]:
        """The same buttons as the floor, with a smaller meaning: nothing is ever granted."""
        if action == "take":
            return [("denied", user)]
        if action == "queue" and user not in self.order:
            self.order.append(user)
            return [("queued", user)]
        if action == "cancel":
            return self.remove(user)
        return []

    def remove(self, user: str) -> list[Event]:
        if user not in self.order:
            return []
        self.order.remove(user)
        return [("dequeued", user)]

    def move(self, user: str, index: int) -> list[Event]:
        if user not in self.order:
            return []
        self.order.remove(user)
        self.order.insert(max(0, min(index, len(self.order))), user)
        return [("moved", user)]

    def clear(self) -> None:
        self.order.clear()
