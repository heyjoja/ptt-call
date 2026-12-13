"""The people side of a meeting's SQLite file: roles and session tokens (ADR 0030)."""

import logging
import sqlite3

log = logging.getLogger(__name__)


class People:
    _conn: sqlite3.Connection

    def _set_role(self, user: str, role: str) -> None:
        if (
            role == "main"
        ):  # the creator may come back under another name: only one main at a time
            self._conn.execute(
                "UPDATE participants SET role = 'participant' WHERE role = 'main' AND user != ?",
                (user,),
            )
        self._conn.execute(
            "UPDATE participants SET role = ? WHERE user = ?", (role, user)
        )

    def set_session(self, user: str, token_hash: str) -> None:
        try:
            with self._conn:
                self._conn.execute(
                    "UPDATE participants SET session_hash = ? WHERE user = ?",
                    (token_hash, user),
                )
        except sqlite3.Error:  # the session still works from memory
            log.warning("could not save a session", exc_info=True)

    def user_for(self, token_hash: str) -> str | None:
        row = self._conn.execute(
            "SELECT user FROM participants WHERE session_hash = ?", (token_hash,)
        ).fetchone()
        return None if row is None else str(row[0])

    def role_of(self, user: str) -> str:
        row = self._conn.execute(
            "SELECT role FROM participants WHERE user = ?", (user,)
        ).fetchone()
        return "participant" if row is None else str(row[0])
