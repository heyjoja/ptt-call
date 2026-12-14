"""The meeting's notes inside its `chat.sqlite` (ADR 0074): one document, replaced each time it is saved."""

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
  scope TEXT PRIMARY KEY, html TEXT NOT NULL, version INTEGER NOT NULL,
  updated_by TEXT NOT NULL, updated_at TEXT NOT NULL
);
"""
SCOPE = "meeting"  # the only document for now: the notes of the whole meeting


class NotesStore:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        with conn:
            conn.executescript(SCHEMA)

    def load(self) -> tuple[str, int, str] | None:
        row = self._conn.execute(
            "SELECT html, version, updated_by FROM notes WHERE scope = ?", (SCOPE,)
        ).fetchone()
        return None if row is None else (row[0], row[1], row[2])

    def save(self, html: str, version: int, by: str, at: str) -> None:
        with self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO notes (scope, html, version, updated_by, updated_at) VALUES (?, ?, ?, ?, ?)",
                (SCOPE, html, version, by, at),
            )
