"""What the room knows about each person's connection (ADR 0031).

A client reports its measured round trip with its pings. A slow link gets proportionally more patience before its
speaker counts as lost or its claim as unanswered. The turn limit never stretches, and the extra time is capped.
"""

from ptt_call.floor import Floor

MAX_SLACK = 20.0  # seconds of extra patience, whatever a client claims


class Links:
    def __init__(self, floor: Floor) -> None:
        self._floor = floor

    def note(self, user: str, rtt_ms: float | None) -> None:
        if rtt_ms is not None:
            self._floor.slack[user] = min(2 * rtt_ms / 1000, MAX_SLACK)

    def forget(self, user: str) -> None:
        self._floor.slack.pop(user, None)
