"""A meeting is created with open microphones or with push to talk, as its creator chooses (ADR 0124)."""

from pathlib import Path

import pytest
from starlette.testclient import TestClient

from ptt_call.restore import restore_room
from ptt_call.server import create_app


def room_of(client: TestClient, code: str):  # type: ignore[no-untyped-def]
    return client.app.state.hub.rooms[code]  # type: ignore[attr-defined]


def test_a_meeting_created_open_starts_with_open_microphones() -> None:
    client = TestClient(create_app())
    code = client.post("/meetings", json={"mode": "open"}).json()["code"]
    assert room_of(client, code).duplex is True


def test_push_to_talk_or_no_choice_starts_with_a_floor() -> None:
    client = TestClient(create_app())
    for body in ({"mode": "ptt"}, {}):
        code = client.post("/meetings", json=body).json()["code"]
        assert room_of(client, code).duplex is False


def test_an_unknown_mode_is_refused() -> None:
    assert (
        TestClient(create_app()).post("/meetings", json={"mode": "loud"}).status_code
        == 422
    )


def test_an_open_meeting_is_still_open_after_a_restart(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PTT_DATA_DIR", str(tmp_path))
    first = TestClient(create_app())
    code = first.post("/meetings", json={"mode": "open"}).json()["code"]
    room_of(first, code).store.close()
    again = create_app().state.hub
    room = restore_room(again, code)
    assert room is not None and room.duplex is True
