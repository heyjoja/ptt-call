"""A meeting may have a title and an agenda, both optional, saved with it (ADR 0080)."""

import sqlite3
from pathlib import Path

import pytest
from pydantic import ValidationError
from starlette.testclient import TestClient

from ptt_call.hub import Hub
from ptt_call.restore import restore_room
from ptt_call.rules import Rules
from ptt_call.store_types import About


def test_the_title_and_the_topics_are_trimmed_and_blank_lines_are_not_topics() -> None:
    about = Rules(
        title="  Daily  ", agenda=["  Status ", "", "   ", "Blockers"]
    ).about()
    assert about == About("Daily", ("Status", "Blockers"))


def test_neither_is_required() -> None:
    assert Rules().about() == About("", ())


@pytest.mark.parametrize(
    "bad", [{"title": "x" * 81}, {"agenda": ["a"] * 21}, {"agenda": ["x" * 121]}]
)
def test_a_title_or_an_agenda_that_is_too_long_is_refused(
    bad: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        Rules(**bad)  # type: ignore[arg-type]


def test_they_are_saved_with_the_meeting_and_come_back(tmp_path: Path) -> None:
    hub = Hub(turn_limit=60)
    hub.data_dir = tmp_path
    code, _ = hub.create(0.0, about=About("Daily", ("Status", "Blockers")))
    hub.rooms[code].store.close()
    again = Hub(turn_limit=60)
    again.data_dir = tmp_path
    room = restore_room(again, code)
    assert room is not None and room.about == About("Daily", ("Status", "Blockers"))
    snapshot = room._snapshot(0.0)
    assert (snapshot["title"], snapshot["agenda"]) == ("Daily", ["Status", "Blockers"])
    room.store.close()


def test_a_meeting_saved_before_titles_existed_opens_without_them(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "old"
    folder.mkdir()
    conn = sqlite3.connect(folder / "chat.sqlite")
    conn.executescript(
        """CREATE TABLE meeting (id INTEGER PRIMARY KEY CHECK (id = 1), code TEXT NOT NULL, created_at TEXT NOT NULL,
        turn_limit REAL NOT NULL, claim_limit REAL NOT NULL, creator_hash TEXT NOT NULL,
        duplex INTEGER NOT NULL DEFAULT 0, ended INTEGER NOT NULL DEFAULT 0, board INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE participants (user TEXT PRIMARY KEY, role TEXT NOT NULL DEFAULT 'participant', session_hash TEXT UNIQUE,
        first_seen TEXT NOT NULL, last_seen TEXT NOT NULL, connected INTEGER NOT NULL DEFAULT 0, joins INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE queue (kind TEXT NOT NULL, position INTEGER NOT NULL, user TEXT NOT NULL, PRIMARY KEY (kind, position));
        INSERT INTO meeting VALUES (1, 'old', '2026-12-01T00:00:00+00:00', 60, 7, 'h', 0, 0, 0);"""
    )
    conn.commit()
    conn.close()
    hub = Hub(turn_limit=60)
    hub.data_dir = tmp_path
    room = restore_room(hub, "old")
    assert room is not None and room.about == About()
    room.store.close()


def test_a_meeting_created_over_http_tells_everybody_its_title_and_agenda(
    client: TestClient,
) -> None:
    code = client.post(
        "/meetings", json={"title": "Weekly", "agenda": ["One", "", "Two"]}
    ).json()["code"]
    with client.websocket_connect(f"/ws/{code}?user=ana") as ws:
        joined = ws.receive_json()
    assert (joined["title"], joined["agenda"]) == ("Weekly", ["One", "Two"])


def test_a_title_that_is_too_long_is_refused_over_http(client: TestClient) -> None:
    assert client.post("/meetings", json={"title": "x" * 200}).status_code == 422
