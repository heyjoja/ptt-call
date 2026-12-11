"""Floor: the FIFO queue and leaving it."""

from tests.floor_support import busy, make


def test_enqueue_while_busy_queues_in_order() -> None:
    floor = busy("bob")
    assert floor.enqueue("cy", 1) == [("queued", "cy")]
    assert floor.queue == ["bob", "cy"]


def test_enqueue_is_idempotent_for_holder_pending_and_queued() -> None:
    floor = busy("bob", "cy")
    assert floor.enqueue("ana", 1) == []  # holder
    assert floor.enqueue("cy", 1) == []  # already queued
    floor.release("ana", 2)  # bob is now pending
    assert floor.enqueue("bob", 3) == []
    assert floor.queue == ["cy"]


def test_enqueue_on_idle_floor_assigns_immediately() -> None:
    floor = make()
    assert floor.enqueue("ana", 0) == [("assigned", "ana")]
    assert floor.pending == "ana"


def test_leave_covers_queued_pending_holder_and_unknown() -> None:
    floor = busy("bob", "cy", "dan")
    assert floor.leave("dan", 1) == [("dequeued", "dan")]
    assert floor.leave("ana", 2) == [("released", "ana"), ("assigned", "bob")]
    assert floor.leave("bob", 3) == [("dequeued", "bob"), ("assigned", "cy")]
    assert floor.leave("zed", 4) == []
