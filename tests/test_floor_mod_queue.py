"""ModeratedFloor: managing the queue and adjusting the limits (ADR 0010, slice 2)."""

import pytest

from tests.floor_support import CLAIM, LIMIT, mod_busy


def test_move_reorders_the_queue_and_clamps_the_index() -> None:
    floor = mod_busy("bob", "cy", "dan")
    assert floor.move("dan", 0) == [("moved", "dan")]
    assert floor.queue == ["dan", "bob", "cy"]
    floor.move("dan", 99)
    assert floor.queue == ["bob", "cy", "dan"]
    floor.move("bob", -5)
    assert floor.queue == ["bob", "cy", "dan"]


def test_move_ignores_users_who_are_not_queued() -> None:
    floor = mod_busy("bob")
    assert floor.move("ana", 0) == [] and floor.move("zed", 0) == []


def test_remove_drops_a_queued_user_only() -> None:
    floor = mod_busy("bob", "cy")
    assert floor.remove("bob") == [("dequeued", "bob")]
    assert floor.queue == ["cy"]
    assert floor.remove("ana") == [] and floor.remove("zed") == []  # speaker, stranger
    assert floor.holder == "ana"


def test_new_limits_apply_to_future_turns_not_the_running_one() -> None:
    floor = mod_busy("bob")
    floor.set_limits(turn_limit=10, claim_limit=2)
    assert floor.tick(10) == []  # ana was granted under the old 60 s limit
    floor.release("ana", 20)  # bob pending with the new 2 s claim window
    assert floor.tick(22) == [("skipped", "bob")]
    floor.take("cy", 30)
    assert floor.tick(40) == [("expired", "cy")]  # new 10 s turn limit


@pytest.mark.parametrize("turn, claim", [(0, None), (None, -1), (0, 0)])
def test_invalid_limits_are_rejected_and_change_nothing(
    turn: float | None, claim: float | None
) -> None:
    floor = mod_busy()
    with pytest.raises(ValueError):
        floor.set_limits(turn_limit=turn, claim_limit=claim)
    assert (floor.turn_limit, floor.claim_limit) == (LIMIT, CLAIM)
