"""One meeting's `whiteboard.sqlite`: the strokes, written as they are drawn (ADR 0044)."""

import json
import logging
import sqlite3
from pathlib import Path

from ptt_call.store_db import BOARD_FILE, BOARD_SCHEMA, connect, folder_for
from ptt_call.whiteboard import Stroke

log = logging.getLogger(__name__)


class BoardStore:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    @classmethod
    def at(cls, root: Path, code: str) -> "BoardStore":
        """Open the meeting's board file, creating it (and the folder) when it is not there yet."""
        folder = folder_for(root, code)
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        conn = connect(folder / BOARD_FILE, BOARD_SCHEMA)
        columns = {row[1] for row in conn.execute("PRAGMA table_info(strokes)")}
        if (
            "kind" not in columns
        ):  # a board saved before shapes and texts existed: all pen strokes
            with conn:
                conn.execute(
                    "ALTER TABLE strokes ADD COLUMN kind INTEGER NOT NULL DEFAULT 0"
                )
                conn.execute(
                    "ALTER TABLE strokes ADD COLUMN text TEXT NOT NULL DEFAULT ''"
                )
        return cls(conn)

    def load(self) -> list[Stroke]:
        rows = self._conn.execute(
            "SELECT id, user, color, width, points, kind, text FROM strokes WHERE erased = 0 ORDER BY id"
        )
        return [
            Stroke(i, u, c, w, tuple(json.loads(p)), k, x)
            for i, u, c, w, p, k, x in rows
        ]

    def next_id(self) -> int:
        """Past every id ever used, erased ones too, so an id is never given twice."""
        return int(
            self._conn.execute(
                "SELECT COALESCE(MAX(id), 0) + 1 FROM strokes"
            ).fetchone()[0]
        )

    def save(self, stroke: Stroke) -> None:
        self._write(
            "INSERT INTO strokes (id, user, color, width, points, kind, text) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (*stroke[:4], json.dumps(stroke.points), stroke.kind, stroke.text),
        )

    def move(self, stroke_id: int, points: tuple[int, ...]) -> None:
        self._write(
            "UPDATE strokes SET points = ? WHERE id = ?",
            (json.dumps(points), stroke_id),
        )

    def drop(self, stroke_id: int) -> None:
        self._write("UPDATE strokes SET erased = 1 WHERE id = ?", (stroke_id,))

    def _write(self, sql: str, args: tuple[object, ...]) -> None:
        """A failing disk is logged and the board carries on from memory."""
        try:
            with self._conn:
                self._conn.execute(sql, args)
        except sqlite3.Error:
            log.warning("could not save the whiteboard", exc_info=True)

    def close(self) -> None:
        self._conn.close()
