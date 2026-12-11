"""Floor: holder heartbeat (ADR 0008)."""

from tests.floor_support import BEAT, LIMIT, held_with_queue


def test_holder_without_heartbeat_loses_the_floor() -> None:
    floor = held_with_queue("bob")
    assert floor.tick(BEAT - 0.1) == []
    assert floor.tick(BEAT) == [("lost", "ana"), ("assigned", "bob")]


def test_heartbeat_keeps_the_holder_alive() -> None:
    floor = held_with_queue()
    floor.beat("ana", 2)
    assert floor.tick(4) == []
    assert floor.tick(2 + BEAT) == [("lost", "ana")]


def test_heartbeat_from_non_holder_is_ignored() -> None:
    floor = held_with_queue("bob")
    assert floor.beat("bob", 2) == []
    assert floor.tick(BEAT) == [("lost", "ana"), ("assigned", "bob")]


def test_heartbeat_does_not_extend_the_turn_limit() -> None:
    floor = held_with_queue()
    for t in range(2, int(LIMIT), 2):
        floor.beat("ana", t)
        assert floor.tick(t) == []
    floor.beat("ana", LIMIT - 1)
    assert floor.tick(LIMIT) == [("expired", "ana")]


def test_new_holder_starts_with_a_fresh_heartbeat() -> None:
    floor = held_with_queue("bob")
    floor.release("ana", 10)  # bob pending
    floor.take("bob", 12)
    assert floor.tick(12 + BEAT - 0.1) == []
    assert floor.tick(12 + BEAT) == [("lost", "bob")]
