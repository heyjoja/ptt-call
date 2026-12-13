"""Whiteboard: the strokes of one meeting, their limits, erase and undo (ADR 0044)."""

import pytest

from ptt_call import whiteboard
from ptt_call.whiteboard import Draft, Whiteboard

DOT = Draft(color=1, width=4, points=(10, 20))


def test_a_stroke_gets_the_next_id_and_the_name_of_its_author() -> None:
    board = Whiteboard()
    first, second = board.add("ana", DOT), board.add("bob", DOT)
    assert first and second
    assert (first.id, first.user, second.id) == (1, "ana", 2)
    assert [s.id for s in board.state()] == [1, 2]


def test_erase_removes_a_stroke_once_and_says_whether_it_did() -> None:
    board = Whiteboard()
    stroke = board.add("ana", DOT)
    assert stroke and board.erase(stroke.id) and not board.erase(stroke.id)
    assert board.state() == []


def test_undo_removes_only_the_last_stroke_of_that_person() -> None:
    board = Whiteboard()
    board.add("ana", DOT)
    mine, theirs = board.add("bob", DOT), board.add("ana", DOT)
    assert theirs and mine
    assert board.undo("bob") == mine.id
    assert board.undo("bob") is None
    assert [s.id for s in board.state()] == [1, 3]


def test_too_many_strokes_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(whiteboard, "MAX_STROKES", 2)
    board = Whiteboard()
    assert board.add("ana", DOT) and board.add("ana", DOT)
    assert board.add("ana", DOT) is None


def test_too_many_numbers_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(whiteboard, "MAX_NUMBERS", 3)
    board = Whiteboard()
    assert board.add("ana", DOT)
    assert board.add("ana", DOT) is None  # 2 + 2 > 3


def test_erasing_gives_room_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(whiteboard, "MAX_STROKES", 1)
    board = Whiteboard()
    stroke = board.add("ana", DOT)
    assert stroke
    board.erase(stroke.id)
    assert board.add("ana", DOT)
