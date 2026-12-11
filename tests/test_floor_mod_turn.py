"""ModeratedFloor: cutting the speaker and giving the floor (ADR 0010, slice 2)."""

from tests.floor_support import CLAIM, mod_busy


def test_cut_takes_the_floor_from_the_speaker_and_assigns_the_next() -> None:
    floor = mod_busy("bob", "cy")
    assert floor.cut(5) == [("cut", "ana"), ("assigned", "bob")]
    assert (floor.holder, floor.pending, floor.queue) == (None, "bob", ["cy"])
    assert "ana" not in floor.queue  # a cut speaker is not re-queued


def test_cut_with_an_empty_queue_opens_the_floor() -> None:
    floor = mod_busy()
    assert floor.cut(5) == [("cut", "ana")]
    assert floor.take("bob", 6) == [("granted", "bob")]


def test_cut_also_removes_a_pending_user() -> None:
    floor = mod_busy("bob", "cy")
    floor.release("ana", 1)  # bob pending
    assert floor.cut(2) == [("cut", "bob"), ("assigned", "cy")]


def test_cut_on_an_idle_floor_does_nothing() -> None:
    floor = mod_busy()
    floor.release("ana", 1)
    assert floor.cut(2) == []


def test_give_jumps_the_queue_while_the_floor_is_busy() -> None:
    floor = mod_busy("bob", "cy")
    assert floor.give("dan", 1) == [("moved", "dan")]
    assert floor.queue == ["dan", "bob", "cy"]
    assert floor.release("ana", 2) == [("released", "ana"), ("assigned", "dan")]


def test_give_moves_an_already_queued_user_to_the_front() -> None:
    floor = mod_busy("bob", "cy")
    floor.give("cy", 1)
    assert floor.queue == ["cy", "bob"]


def test_give_on_an_idle_floor_assigns_with_a_claim_window() -> None:
    floor = mod_busy()
    floor.release("ana", 1)
    assert floor.give("bob", 2) == [("assigned", "bob")]
    assert floor.tick(2 + CLAIM) == [("skipped", "bob")]  # still has to claim it


def test_give_to_the_speaker_or_the_pending_user_is_a_noop() -> None:
    floor = mod_busy("bob")
    assert floor.give("ana", 1) == []
    floor.release("ana", 2)  # bob pending
    assert floor.give("bob", 3) == []


def test_give_then_cut_hands_the_floor_to_the_chosen_user() -> None:
    floor = mod_busy("bob")
    floor.give("cy", 1)
    assert floor.cut(2) == [("cut", "ana"), ("assigned", "cy")]
    assert floor.queue == ["bob"]
