"""Floor: pressing PTT and releasing it."""

from tests.floor_support import busy, make


def test_free_floor_goes_to_first_who_presses() -> None:
    floor = make()
    assert floor.take("ana", 0) == [("granted", "ana")]
    assert floor.holder == "ana"


def test_take_is_a_noop_for_the_holder() -> None:
    assert busy().take("ana", 1) == []


def test_take_while_busy_is_denied_and_not_queued() -> None:
    floor = busy()
    assert floor.take("bob", 1) == [("denied", "bob")]
    assert floor.queue == []


def test_release_assigns_next_in_queue() -> None:
    floor = busy("bob", "cy")
    assert floor.release("ana", 5) == [("released", "ana"), ("assigned", "bob")]
    assert (floor.holder, floor.pending, floor.queue) == (None, "bob", ["cy"])


def test_release_with_empty_queue_leaves_floor_open() -> None:
    floor = busy()
    assert floor.release("ana", 3) == [("released", "ana")]
    assert floor.take("bob", 4) == [("granted", "bob")]


def test_release_by_non_holder_does_nothing() -> None:
    floor = busy("bob")
    floor.release("ana", 1)  # bob pending
    for user in ("bob", "zed"):
        assert floor.release(user, 2) == []
    assert floor.pending == "bob"


def test_queue_has_priority_over_pressing_space() -> None:
    floor = busy("bob")
    floor.release("ana", 1)  # bob pending
    assert floor.take("cy", 2) == [("denied", "cy")]
    assert floor.take("bob", 3) == [("granted", "bob")]
