"""A meeting's polls inside its `chat.sqlite`: the question, the options and the ballots (ADR 0073).

Who voted and what was voted are kept apart on purpose. A ballot is the hash of a secret that only its owner's browser
holds; a voter is a hash of the poll and the name. Nothing joins the two, and both tables are WITHOUT ROWID, so not even
the order they were written in survives: the file cannot say who voted for what, not even to the person who runs it.
"""

import json
import sqlite3
from typing import NamedTuple

SCHEMA = """
CREATE TABLE IF NOT EXISTS polls (
  id INTEGER PRIMARY KEY, question TEXT NOT NULL, options TEXT NOT NULL,
  allow_change INTEGER NOT NULL, status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS poll_ballots (
  poll_id INTEGER NOT NULL, ballot TEXT NOT NULL, option INTEGER NOT NULL,
  PRIMARY KEY (poll_id, ballot)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS poll_voters (
  poll_id INTEGER NOT NULL, voter TEXT NOT NULL,
  PRIMARY KEY (poll_id, voter)
) WITHOUT ROWID;
"""


class SavedPoll(NamedTuple):
    id: int
    question: str
    options: tuple[str, ...]
    allow_change: bool
    status: str
    ballots: dict[str, int]
    voters: set[str]


class PollStore:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        with conn:
            conn.executescript(SCHEMA)

    def next_id(self) -> int:
        return int(
            self._conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM polls").fetchone()[
                0
            ]
        )

    def add(
        self, poll_id: int, question: str, options: tuple[str, ...], allow_change: bool
    ) -> None:
        self._write(
            "INSERT INTO polls (id, question, options, allow_change, status) VALUES (?, ?, ?, ?, 'open')",
            (poll_id, question, json.dumps(options), allow_change),
        )

    def set_status(self, poll_id: int, status: str) -> None:
        self._write("UPDATE polls SET status = ? WHERE id = ?", (status, poll_id))

    def ballot(self, poll_id: int, ballot: str, option: int) -> None:
        self._write(
            "INSERT OR REPLACE INTO poll_ballots (poll_id, ballot, option) VALUES (?, ?, ?)",
            (poll_id, ballot, option),
        )

    def voter(self, poll_id: int, voter: str) -> None:
        self._write(
            "INSERT OR IGNORE INTO poll_voters (poll_id, voter) VALUES (?, ?)",
            (poll_id, voter),
        )

    def load(self) -> SavedPoll | None:
        """The newest poll, unless it was hidden."""
        row = self._conn.execute(
            "SELECT id, question, options, allow_change, status FROM polls ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if row is None or row[4] == "hidden":
            return None
        ballots = dict(
            self._conn.execute(
                "SELECT ballot, option FROM poll_ballots WHERE poll_id = ?", (row[0],)
            )
        )
        voters = {
            v
            for (v,) in self._conn.execute(
                "SELECT voter FROM poll_voters WHERE poll_id = ?", (row[0],)
            )
        }
        return SavedPoll(
            row[0],
            row[1],
            tuple(json.loads(row[2])),
            bool(row[3]),
            row[4],
            ballots,
            voters,
        )

    def _write(self, sql: str, args: tuple[object, ...]) -> None:
        with self._conn:
            self._conn.execute(sql, args)
