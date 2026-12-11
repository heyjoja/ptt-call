"""Registry of rooms. Empty rooms are dropped."""

from ptt_call.room import Room


class Hub:
    def __init__(
        self, turn_limit: float, claim_limit: float = 7.0, beat_limit: float = 3.0
    ) -> None:
        self.turn_limit = turn_limit
        self.claim_limit = claim_limit
        self.beat_limit = beat_limit
        self.rooms: dict[str, Room] = {}

    def room(self, name: str) -> Room:
        if name not in self.rooms:
            self.rooms[name] = Room(self.turn_limit, self.claim_limit, self.beat_limit)
        return self.rooms[name]

    async def leave(self, name: str, user: str, now: float) -> None:
        room = self.rooms[name]
        await room.leave(user, now)
        if not room.members:
            del self.rooms[name]

    async def tick(self, now: float) -> None:
        for room in list(self.rooms.values()):
            await room.tick(now)
