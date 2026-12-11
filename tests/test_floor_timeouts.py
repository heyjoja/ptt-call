"""Floor: turn limit, claim window and limit validation."""

import pytest

from ptt_call.floor import Floor
from tests.floor_support import CLAIM, LIMIT, busy, make


def test_pending_user_who_takes_gets_a_full_turn() -> None:
    floor = busy("bob")
    floor.release("ana", 0)
    floor.take("bob", CLAIM - 1)
    assert floor.tick(CLAIM - 1 + LIMIT - 1) == []
    assert floor.tick(CLAIM - 1 + LIMIT) == [("expired", "bob")]


def test_unclaimed_turn_is_skipped_after_claim_window() -> None:
    floor = busy("bob", "cy")
    floor.release("ana", 0)
    assert floor.tick(CLAIM - 1) == []
    assert floor.tick(CLAIM) == [("skipped", "bob"), ("assigned", "cy")]
    assert floor.pending == "cy"


def test_next_pending_gets_a_fresh_claim_window() -> None:
    floor = busy("bob", "cy")
    floor.release("ana", 0)
    floor.tick(CLAIM)
    assert floor.tick(CLAIM + CLAIM - 1) == []
    assert floor.tick(CLAIM + CLAIM) == [("skipped", "cy")]


def test_skipping_last_pending_opens_the_floor() -> None:
    floor = busy("bob")
    floor.release("ana", 0)
    floor.tick(CLAIM)
    assert floor.take("cy", CLAIM + 1) == [("granted", "cy")]


def test_turn_expires_and_assigns_next() -> None:
    floor = busy("bob")
    assert floor.tick(LIMIT - 1) == []
    assert floor.tick(LIMIT) == [("expired", "ana"), ("assigned", "bob")]


def test_tick_on_idle_floor_does_nothing() -> None:
    assert make().tick(1000) == []


def test_remaining_tracks_turn_and_claim_windows() -> None:
    floor = make()
    assert floor.remaining(0) is None
    floor.take("ana", 0)
    floor.enqueue("bob", 0)
    assert floor.remaining(20) == LIMIT - 20
    floor.release("ana", 30)
    assert floor.remaining(32) == CLAIM - 2
    assert floor.remaining(30 + CLAIM + 5) == 0


@pytest.mark.parametrize("turn, claim, beat", [(0, 7, 3), (60, 0, 3), (60, 7, 0)])
def test_invalid_limits_rejected(turn: float, claim: float, beat: float) -> None:
    with pytest.raises(ValueError):
        Floor(turn_limit=turn, claim_limit=claim, beat_limit=beat)
