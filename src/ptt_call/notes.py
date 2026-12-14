"""The notes of one meeting: a single rich-text document that everybody shares and that is saved as it changes (ADR 0074)."""

from datetime import UTC, datetime

from ptt_call.notes_html import clean
from ptt_call.notes_store import NotesStore

MAX_CHARS = 100_000  # after cleaning


class Notes:
    def __init__(self, db: NotesStore | None = None) -> None:
        self._db = db
        self._html, self._version, self._by = "", 0, ""
        if db and (saved := db.load()):
            self._html, self._version, self._by = saved

    def set(self, user: str, html: str) -> int | None:
        """Replace the document. The new version, or None when it is too big. Last write wins."""
        cleaned = clean(html)
        if len(cleaned) > MAX_CHARS:
            return None
        self._html, self._by, self._version = cleaned, user, self._version + 1
        if self._db:
            self._db.save(
                cleaned,
                self._version,
                user,
                datetime.now(UTC).isoformat(timespec="seconds"),
            )
        return self._version

    def current(self) -> dict[str, object] | None:
        if not self._version:
            return None
        return {"html": self._html, "version": self._version, "by": self._by}
