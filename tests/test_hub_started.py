"""The call's clock counts from the meeting's creation, also after it left memory (ADR 0059)."""

import sqlite3
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from ptt_call.hub import Hub
from ptt_call.restore import restore_room


def test_a_restored_meeting_keeps_the_time_it_started(tmp_path: Path) -> None:
    hub = Hub(turn_limit=60)
    hub.data_dir = tmp_path
    code, _ = hub.create(0.0)
    hub.rooms[code].store.close()
    ago = (datetime.now(UTC) - timedelta(minutes=10)).isoformat(timespec="seconds")
    with sqlite3.connect(tmp_path / code / "chat.sqlite") as conn:
        conn.execute("UPDATE meeting SET created_at = ?", (ago,))
    again = Hub(turn_limit=60)
    again.data_dir = tmp_path
    room = restore_room(again, code)
    assert room is not None
    room.store.close()
    assert 595 <= time.monotonic() - room.started <= 605  # it began about 600 s ago
