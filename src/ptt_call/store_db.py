"""SQLite plumbing for a meeting's `chat.sqlite`: where it lives, its schema, and opening it (ADR 0030)."""

import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

FILE = "chat.sqlite"
BOARD_FILE = "whiteboard.sqlite"
VERSION = 2  # 2: meeting.board, whether the whiteboard is shown (ADR 0047)
_CODE = re.compile(
    r"[A-Za-z0-9_-]{1,32}"
)  # the same alphabet as meeting codes: safe as a folder name

SCHEMA = """
CREATE TABLE meeting (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  code TEXT NOT NULL, created_at TEXT NOT NULL,
  turn_limit REAL NOT NULL, claim_limit REAL NOT NULL,
  creator_hash TEXT NOT NULL,
  duplex INTEGER NOT NULL DEFAULT 0, ended INTEGER NOT NULL DEFAULT 0,
  board INTEGER NOT NULL DEFAULT 0,
  title TEXT NOT NULL DEFAULT '', agenda TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE participants (
  user TEXT PRIMARY KEY,
  role TEXT NOT NULL DEFAULT 'participant',
  session_hash TEXT UNIQUE,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  connected INTEGER NOT NULL DEFAULT 0,
  joins INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE queue (
  kind TEXT NOT NULL, position INTEGER NOT NULL, user TEXT NOT NULL,
  PRIMARY KEY (kind, position)
);
"""
BOARD_SCHEMA = """
CREATE TABLE strokes (
  id INTEGER PRIMARY KEY, user TEXT NOT NULL,
  color INTEGER NOT NULL, width INTEGER NOT NULL,
  points TEXT NOT NULL, erased INTEGER NOT NULL DEFAULT 0,
  kind INTEGER NOT NULL DEFAULT 0, text TEXT NOT NULL DEFAULT ''
);
"""


def folder_for(root: Path, code: str) -> Path:
    if not _CODE.fullmatch(code):
        raise ValueError("not a meeting code")
    return root / code


def stamp() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def connect(path: Path, schema: str = SCHEMA) -> sqlite3.Connection:
    """Open (or create) the file; a new one gets the schema, and the version marks it for later changes."""
    fresh = not path.exists()
    if fresh:
        path.touch(
            mode=0o600
        )  # before SQLite makes its -wal and -shm files: they copy this file's mode
    conn = sqlite3.connect(
        path, check_same_thread=False
    )  # used from the event loop only
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    if fresh:
        conn.executescript(schema)
        conn.execute(f"PRAGMA user_version = {VERSION}")
    return conn
