"""Hands: in open-microphone mode "request the floor" only says "I want to speak" (ADR 0028)."""

from ptt_call.hands import Hands


def test_raising_a_hand_lines_you_up_once() -> None:
    hands = Hands()
    assert hands.act("ana", "queue") == [("queued", "ana")]
    assert hands.act("ana", "queue") == []
    assert hands.order == ["ana"]


def test_hands_keep_the_order_they_were_raised_in() -> None:
    hands = Hands()
    for user in ("ana", "bob", "cy"):
        hands.act(user, "queue")
    assert hands.order == ["ana", "bob", "cy"]


def test_lowering_a_hand_that_is_not_up_does_nothing() -> None:
    hands = Hands()
    hands.act("ana", "queue")
    assert hands.act("bob", "cancel") == []
    assert hands.act("ana", "cancel") == [("dequeued", "ana")]
    assert hands.order == []


def test_taking_the_floor_has_no_meaning_here() -> None:
    assert Hands().act("ana", "take") == [("denied", "ana")]


def test_the_other_floor_actions_are_ignored() -> None:
    hands = Hands()
    assert [hands.act("ana", a) for a in ("release", "beat")] == [[], []]


def test_a_moderator_can_reorder_and_remove() -> None:
    hands = Hands()
    for user in ("ana", "bob", "cy"):
        hands.act(user, "queue")
    assert hands.move("cy", 0) == [("moved", "cy")]
    assert hands.order == ["cy", "ana", "bob"]
    assert hands.move("dan", 0) == []
    assert hands.remove("ana") == [("dequeued", "ana")]
    assert hands.remove("ana") == []


def test_clear_lowers_every_hand() -> None:
    hands = Hands()
    hands.act("ana", "queue")
    hands.clear()
    assert hands.order == []
