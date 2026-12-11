"""Shared limits and Floor builders for the floor tests."""

from ptt_call.floor import Floor
from ptt_call.moderated_floor import ModeratedFloor

LIMIT = 60.0
CLAIM = 7.0
BEAT = 3.0
NO_BEAT_LIMIT = 1e9  # most tests are not about heartbeats


def make(beat_limit: float = NO_BEAT_LIMIT) -> Floor:
    return Floor(turn_limit=LIMIT, claim_limit=CLAIM, beat_limit=beat_limit)


def busy(*queued: str) -> Floor:
    """ana holds the floor; `queued` wait in order."""
    floor = make()
    floor.take("ana", 0)
    for user in queued:
        floor.enqueue(user, 0)
    return floor


def held_with_queue(*queued: str) -> Floor:
    floor = make(BEAT)
    floor.take("ana", 0)
    for user in queued:
        floor.enqueue(user, 0)
    return floor


def mod_busy(*queued: str) -> ModeratedFloor:
    """Like busy(), but with the moderator powers."""
    floor = ModeratedFloor(
        turn_limit=LIMIT, claim_limit=CLAIM, beat_limit=NO_BEAT_LIMIT
    )
    floor.take("ana", 0)
    for user in queued:
        floor.enqueue(user, 0)
    return floor
