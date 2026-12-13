"""ModeratedFloor.clear: open-microphone mode does not use the floor at all (ADR 0028)."""

from ptt_call.moderated_floor import ModeratedFloor


def busy() -> ModeratedFloor:
    floor = ModeratedFloor(turn_limit=60)
    floor.take("ana", 0)
    floor.enqueue("bob", 1)
    floor.enqueue("cy", 2)
    return floor


def test_clear_drops_the_holder_and_the_whole_queue() -> None:
    floor = busy()
    assert floor.clear() == [("cut", "ana")]
    assert (floor.holder, floor.pending, floor.queue) == (None, None, [])


def test_clear_also_drops_a_pending_claim() -> None:
    floor = busy()
    floor.release("ana", 5)  # bob is now pending
    assert floor.clear() == [("cut", "bob")]
    assert floor.pending is None and floor.queue == []


def test_clear_on_an_idle_floor_does_nothing() -> None:
    floor = ModeratedFloor(turn_limit=60)
    assert floor.clear() == []
    assert floor.take("ana", 0) == [("granted", "ana")]  # and the floor still works
