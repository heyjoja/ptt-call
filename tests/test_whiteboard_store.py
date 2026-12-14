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


def test_a_shape_and_a_text_come_back_with_their_kind(tmp_path: Path) -> None:
    board = Whiteboard(BoardStore.at(tmp_path, "abc"))
    circle = board.add("ana", Draft(1, 4, (5, 5, 9, 5), kind=3))
    words = board.add("ana", Draft(2, 6, (7, 8), kind=4, text="hola"))
    board.close()
    again = Whiteboard(BoardStore.at(tmp_path, "abc"))
    assert again.state() == [circle, words]
    again.close()


def test_a_board_saved_before_shapes_existed_opens_and_keeps_its_strokes(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "old"
    folder.mkdir()
    conn = sqlite3.connect(folder / "whiteboard.sqlite")
    conn.executescript(
        """CREATE TABLE strokes (id INTEGER PRIMARY KEY, user TEXT NOT NULL, color INTEGER NOT NULL,
        width INTEGER NOT NULL, points TEXT NOT NULL, erased INTEGER NOT NULL DEFAULT 0);
        INSERT INTO strokes VALUES (1, 'ana', 2, 6, '[1, 2, 3, 4]', 0);"""
    )
    conn.commit()
    conn.close()
    board = Whiteboard(BoardStore.at(tmp_path, "old"))
    (old,) = board.state()
    assert (old.points, old.kind, old.text) == ((1, 2, 3, 4), 0, "")
    assert board.add(
        "ana", Draft(1, 4, (0, 0, 5, 5), kind=1)
    )  # and new ones can be written
    board.close()
