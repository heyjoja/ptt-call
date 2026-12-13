"""MeetingStore: one folder and one SQLite file per meeting (ADR 0030)."""

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from ptt_call.null_store import NullStore
from ptt_call.store import MeetingStore
from ptt_call.store_types import Limits, NewMeeting, Saved, digest

QUIET = Saved(duplex=False, ended=False, hands=())


OPENED: list[MeetingStore] = []


@pytest.fixture(autouse=True)
def _close_stores() -> Iterator[None]:
    yield
    for store in OPENED:
        store.close()  # closing twice is harmless
    OPENED.clear()


def fresh(root: Path, code: str = "abc") -> MeetingStore:
    store = MeetingStore.create(root, NewMeeting(code, Limits(60, 7), digest("secret")))
    OPENED.append(store)
    return store


def reopen(root: Path, code: str = "abc") -> MeetingStore | None:
    store = MeetingStore.open(root, code)
    if store:
        OPENED.append(store)
    return store


def test_each_meeting_gets_its_own_folder_with_chat_sqlite(tmp_path: Path) -> None:
    fresh(tmp_path, "abc")
    fresh(tmp_path, "xyz")
    assert (tmp_path / "abc" / "chat.sqlite").is_file()
    assert (tmp_path / "xyz" / "chat.sqlite").is_file()


def test_the_configuration_comes_back_after_reopening(tmp_path: Path) -> None:
    fresh(tmp_path).close()
    data = reopen(tmp_path).load()  # type: ignore[union-attr]
    assert data.limits == Limits(60, 7) and data.creator_hash == digest("secret")
    assert data.saved == QUIET and data.people == ()


def test_a_missing_or_dangerous_code_opens_nothing(tmp_path: Path) -> None:
    assert MeetingStore.open(tmp_path, "nope") is None
    for code in ("..", "../abc", "a/b", "", "x" * 40):
        assert MeetingStore.open(tmp_path, code) is None


def test_creating_with_a_dangerous_code_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        fresh(tmp_path, "../escape")
    assert not (tmp_path.parent / "escape").exists()


def test_people_are_recorded_when_they_join_and_leave(tmp_path: Path) -> None:
    store = fresh(tmp_path)
    store.record([("joined", "ana")], QUIET, {})
    store.record([("joined", "bob"), ("left", "ana")], QUIET, {})
    people = {p.user: p for p in store.load().people}
    assert people["ana"].connected is False and people["bob"].connected is True


def test_how_many_times_someone_came_in_is_counted(tmp_path: Path) -> None:
    store = fresh(tmp_path)
    for event in ("joined", "left", "joined", "left", "resumed"):
        store.record([(event, "ana")], QUIET, {})
    row = sqlite3.connect(tmp_path / "abc" / "chat.sqlite").execute(
        "SELECT joins, connected FROM participants WHERE user = 'ana'"
    )
    assert row.fetchone() == (2, 1)  # a resume is the same visit, not a new one


def test_a_role_survives_leaving(tmp_path: Path) -> None:
    store = fresh(tmp_path)
    store.record([("joined", "bob")], QUIET, {})
    store.record([("role", "bob")], QUIET, {"bob": "moderator"})
    store.record([("left", "bob")], QUIET, {})
    assert (
        store.role_of("bob") == "moderator" and store.role_of("nobody") == "participant"
    )


def test_there_is_only_one_main_moderator(tmp_path: Path) -> None:
    store = fresh(tmp_path)
    store.record([("joined", "ana"), ("joined", "bob")], QUIET, {})
    store.record([("role", "ana")], QUIET, {"ana": "main"})
    store.record(
        [("role", "bob")], QUIET, {"bob": "main"}
    )  # the creator came back under another name
    assert (store.role_of("ana"), store.role_of("bob")) == ("participant", "main")


def test_a_revoked_role_is_forgotten(tmp_path: Path) -> None:
    store = fresh(tmp_path)
    store.record([("joined", "bob")], QUIET, {})
    store.record([("role", "bob")], QUIET, {"bob": "moderator"})
    store.record([("role", "bob")], QUIET, {})
    assert store.role_of("bob") == "participant"


def test_the_mode_and_the_raised_hands_keep_their_order(tmp_path: Path) -> None:
    store = fresh(tmp_path)
    store.record([("queued", "cy")], Saved(True, False, ("cy", "bob", "ana")), {})
    store.record([("moved", "bob")], Saved(True, False, ("bob", "cy", "ana")), {})
    assert store.load().saved == Saved(True, False, ("bob", "cy", "ana"))


def test_ending_the_meeting_is_recorded(tmp_path: Path) -> None:
    store = fresh(tmp_path)
    store.record([("ended", "ana")], Saved(False, True, ()), {})
    assert store.load().saved.ended is True


def test_a_session_token_is_stored_only_as_a_hash_and_found_again(
    tmp_path: Path,
) -> None:
    store = fresh(tmp_path)
    store.record([("joined", "ana")], QUIET, {})
    store.set_session("ana", digest("my-resume-token"))
    store.close()
    again = reopen(tmp_path)
    assert again is not None
    assert (
        again.user_for(digest("my-resume-token")) == "ana"
        and again.user_for(digest("other")) is None
    )
    raw = (tmp_path / "abc" / "chat.sqlite").read_bytes()
    assert (
        b"my-resume-token" not in raw and b"secret" not in raw
    )  # neither token nor creator token in clear


def test_a_new_session_replaces_the_old_one(tmp_path: Path) -> None:
    store = fresh(tmp_path)
    store.record([("joined", "ana")], QUIET, {})
    store.set_session("ana", digest("first"))
    store.set_session("ana", digest("second"))
    assert (
        store.user_for(digest("first")) is None
        and store.user_for(digest("second")) == "ana"
    )


def test_the_schema_is_versioned_and_reopening_keeps_it(tmp_path: Path) -> None:
    fresh(tmp_path).close()
    reopen(tmp_path)
    version = sqlite3.connect(tmp_path / "abc" / "chat.sqlite").execute(
        "PRAGMA user_version"
    )
    assert version.fetchone() == (2,)  # 2: meeting.board (ADR 0047)


def test_the_folder_is_private_to_the_owner(tmp_path: Path) -> None:
    fresh(tmp_path)
    assert (tmp_path / "abc").stat().st_mode & 0o077 == 0
    assert (tmp_path / "abc" / "chat.sqlite").stat().st_mode & 0o077 == 0


def test_a_failing_disk_never_breaks_the_meeting(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    store = fresh(tmp_path)
    store.close()  # every write from now on fails
    store.record([("joined", "ana")], QUIET, {})  # must not raise
    store.set_session("ana", digest("t"))
    assert "could not save" in caplog.text


def test_the_null_store_remembers_nothing() -> None:
    null = NullStore()
    null.record([("joined", "ana")], QUIET, {})
    null.set_session("ana", "h")
    null.close()
    assert null.user_for("h") is None and null.role_of("ana") == "participant"


def test_every_file_of_a_meeting_is_private_including_the_write_ahead_log(
    tmp_path: Path,
) -> None:
    store = fresh(tmp_path)
    store.record([("joined", "ana")], QUIET, {})  # makes the -wal and -shm files appear
    files = list((tmp_path / "abc").iterdir())
    assert {f.name for f in files} >= {
        "chat.sqlite",
        "chat.sqlite-wal",
        "chat.sqlite-shm",
    }
    assert all(f.stat().st_mode & 0o077 == 0 for f in files)


def test_whether_the_board_is_shown_is_saved_with_the_meeting(tmp_path: Path) -> None:
    store = fresh(tmp_path)
    assert store.load().saved.board is False
    store.record([("board", "ana")], Saved(False, False, (), True), {})
    again = reopen(tmp_path)
    assert again is not None and again.load().saved.board is True


def test_a_meeting_saved_before_the_board_existed_opens_with_it_hidden(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "old"
    folder.mkdir()
    conn = sqlite3.connect(folder / "chat.sqlite")
    conn.executescript(
        """CREATE TABLE meeting (id INTEGER PRIMARY KEY CHECK (id = 1), code TEXT NOT NULL, created_at TEXT NOT NULL,
        turn_limit REAL NOT NULL, claim_limit REAL NOT NULL, creator_hash TEXT NOT NULL,
        duplex INTEGER NOT NULL DEFAULT 0, ended INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE participants (user TEXT PRIMARY KEY, role TEXT NOT NULL DEFAULT 'participant', session_hash TEXT UNIQUE,
        first_seen TEXT NOT NULL, last_seen TEXT NOT NULL, connected INTEGER NOT NULL DEFAULT 0, joins INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE queue (kind TEXT NOT NULL, position INTEGER NOT NULL, user TEXT NOT NULL, PRIMARY KEY (kind, position));
        INSERT INTO meeting VALUES (1, 'old', 'now', 60, 7, 'h', 0, 0);"""
    )
    conn.commit()
    conn.close()
    store = reopen(tmp_path, "old")
    assert store is not None and store.load().saved.board is False
    store.record(
        [("board", "ana")], Saved(False, False, (), True), {}
    )  # and the new column works
    again = reopen(tmp_path, "old")
    assert again is not None and again.load().saved.board is True
