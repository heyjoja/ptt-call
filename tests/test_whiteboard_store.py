"""BoardStore: whiteboard.sqlite inside the meeting's folder (ADR 0044)."""

import sqlite3
import stat
from pathlib import Path

from ptt_call.whiteboard import Draft, Whiteboard
from ptt_call.whiteboard_store import BoardStore

DRAFT = Draft(color=2, width=6, points=(1, 2, 3, 4))


def test_strokes_come_back_after_closing_and_erased_ones_do_not(tmp_path: Path) -> None:
    board = Whiteboard(BoardStore.at(tmp_path, "abc"))
    keep, gone = board.add("ana", DRAFT), board.add("bob", DRAFT)
    assert keep and gone
    board.erase(gone.id)
    board.close()
    again = Whiteboard(BoardStore.at(tmp_path, "abc"))
    assert again.state() == [keep]
    assert again.add("ana", DRAFT).id == gone.id + 1  # type: ignore[union-attr]
    again.close()


def test_the_file_is_private_and_lives_in_the_meeting_folder(tmp_path: Path) -> None:
    BoardStore.at(tmp_path, "abc").close()
    path = tmp_path / "abc" / "whiteboard.sqlite"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_a_code_that_is_not_a_code_never_touches_the_disk(tmp_path: Path) -> None:
    try:
        BoardStore.at(tmp_path, "../x")
    except ValueError:
        return
    raise AssertionError("a path was accepted")


def test_a_failing_disk_is_logged_and_the_board_carries_on(tmp_path: Path) -> None:
    store = BoardStore.at(tmp_path, "abc")
    board = Whiteboard(store)
    store.close()  # every write now fails
    assert board.add("ana", DRAFT)
    assert sqlite3.connect(tmp_path / "abc" / "whiteboard.sqlite").execute(
        "SELECT COUNT(*) FROM strokes"
    ).fetchone() == (0,)
