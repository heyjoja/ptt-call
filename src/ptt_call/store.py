"""One meeting's SQLite file: its configuration, the people who connected, and the raised hands (ADR 0030)."""

import json
import logging
import sqlite3
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

from ptt_call.floor import Event
from ptt_call.notes_store import NotesStore
from ptt_call.poll_store import PollStore
from ptt_call.store_db import FILE, VERSION, connect, folder_for, stamp
from ptt_call.store_people import People
from ptt_call.store_types import About, Limits, NewMeeting, Person, Restored, Saved

log = logging.getLogger(__name__)
_ARRIVES = """INSERT INTO participants (user, first_seen, last_seen, connected, joins)
  VALUES (:user, :ts, :ts, 1, 1)
  ON CONFLICT (user) DO UPDATE SET last_seen = :ts, connected = 1, joins = joins + :joins"""
_EVENTS = {  # a resume is the same visit as before: it does not count as one more
    "joined": (_ARRIVES, 1),
    "resumed": (_ARRIVES, 0),
    "left": (
        "UPDATE participants SET connected = 0, last_seen = :ts WHERE user = :user",
        0,
    ),
}


def _topics(saved: str) -> tuple[str, ...]:
    """The saved agenda; nothing when it cannot be read."""
    try:
        return tuple(str(topic) for topic in json.loads(saved))
    except (ValueError, TypeError):
        return ()


def _age(created: str) -> float:
    """Seconds since the meeting was created; 0 when the saved time cannot be read."""
    try:
        return (datetime.now(UTC) - datetime.fromisoformat(created)).total_seconds()
    except ValueError:
        return 0.0


class MeetingStore(People):
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._last: Saved | None = None

    @classmethod
    def create(cls, root: Path, meeting: NewMeeting) -> "MeetingStore":
        folder = folder_for(root, meeting.code)
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        conn = connect(folder / FILE)
        with conn:
            conn.execute(
                "INSERT INTO meeting (id, code, created_at, turn_limit, claim_limit, creator_hash, title, agenda)"
                " VALUES (1, ?, ?, ?, ?, ?, ?, ?)",
                (
                    meeting.code,
                    stamp(),
                    *meeting.limits,
                    meeting.creator_hash,
                    meeting.about.title,
                    json.dumps(meeting.about.agenda),
                ),
            )
        return cls(conn)

    @classmethod
    def open(cls, root: Path, code: str) -> "MeetingStore | None":
        try:
            path = folder_for(root, code) / FILE
        except ValueError:
            return None
        if not path.is_file():
            return None
        conn = connect(path)
        columns = {row[1] for row in conn.execute("PRAGMA table_info(meeting)")}
        if (
            "board" not in columns
        ):  # a meeting saved before the board existed: it was off
            with conn:
                conn.execute(
                    "ALTER TABLE meeting ADD COLUMN board INTEGER NOT NULL DEFAULT 0"
                )
                conn.execute(f"PRAGMA user_version = {VERSION}")
        with (
            conn
        ):  # a meeting saved before titles and agendas existed has neither (ADR 0080)
            for name, ddl in (
                ("title", "TEXT NOT NULL DEFAULT ''"),
                ("agenda", "TEXT NOT NULL DEFAULT '[]'"),
            ):
                if name not in columns:
                    conn.execute(f"ALTER TABLE meeting ADD COLUMN {name} {ddl}")
        return cls(conn)

    def load(self) -> Restored:
        turn, claim, creator, duplex, ended, board, created, title, agenda = (
            self._conn.execute(
                "SELECT turn_limit, claim_limit, creator_hash, duplex, ended, board, created_at, title, agenda"
                " FROM meeting"
            ).fetchone()
        )
        hands = self._conn.execute(
            "SELECT user FROM queue WHERE kind = 'hands' ORDER BY position"
        )
        return Restored(
            Limits(turn, claim),
            creator,
            Saved(
                bool(duplex), bool(ended), tuple(row[0] for row in hands), bool(board)
            ),
            self.people(),
            _age(created),
            About(title, _topics(agenda)),
        )

    def people(self) -> tuple[Person, ...]:
        """Everybody who ever came into the meeting, in the order they first did."""
        rows = self._conn.execute(
            "SELECT user, role, connected FROM participants ORDER BY first_seen, user"
        )
        return tuple(Person(user, role, bool(on)) for user, role, on in rows)

    def record(
        self, events: list[Event], saved: Saved, roles: Mapping[str, str]
    ) -> None:
        """Write-through: a failing disk is logged and the meeting carries on from memory."""
        try:
            with self._conn:
                self._write(events, roles)
                if saved != self._last:
                    self._save(saved)
                    self._last = saved
        except sqlite3.Error:
            log.warning("could not save the meeting", exc_info=True)

    def _write(self, events: list[Event], roles: Mapping[str, str]) -> None:
        ts = stamp()
        for name, user in events:
            if name in _EVENTS:
                sql, joins = _EVENTS[name]
                self._conn.execute(sql, {"user": user, "ts": ts, "joins": joins})
            elif name == "role":
                self._set_role(user, roles.get(user, "participant"))

    def _save(self, saved: Saved) -> None:
        self._conn.execute(
            "UPDATE meeting SET duplex = ?, ended = ?, board = ?",
            (saved.duplex, saved.ended, saved.board),
        )
        self._conn.execute("DELETE FROM queue WHERE kind = 'hands'")
        self._conn.executemany(
            "INSERT INTO queue (kind, position, user) VALUES ('hands', ?, ?)",
            enumerate(saved.hands),
        )

    def notes_store(self) -> NotesStore:
        """The notes live in the same file (ADR 0074)."""
        return NotesStore(self._conn)

    def poll_store(self) -> PollStore:
        """The polls live in the same file (ADR 0073)."""
        return PollStore(self._conn)

    def close(self) -> None:
        self._conn.close()
