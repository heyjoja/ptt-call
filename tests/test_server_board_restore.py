"""A restarted server brings the whiteboard back from `whiteboard.sqlite` (ADR 0044)."""

from pathlib import Path

import pytest
from starlette.testclient import TestClient

from ptt_call.server import create_app
from tests.test_server_board import STROKE, until


def test_the_drawing_survives_a_restart_and_lives_in_the_meetings_folder(
    tmp_path: Path,
) -> None:
    with TestClient(create_app(turn_limit=60)) as first:
        made = first.post("/meetings").json()
        code = made["code"]
        with first.websocket_connect(
            f"/ws/{code}?user=ana&token={made['token']}"
        ) as ana:
            ana.send_json({"type": "board", "on": True})
            until(ana, "board")
            ana.send_json(STROKE)
            until(ana, "wb_stroke")
    assert (tmp_path / "data" / code / "whiteboard.sqlite").is_file()
    with (
        TestClient(create_app(turn_limit=60)) as second,
        second.websocket_connect(f"/ws/{code}?user=bob") as bob,
    ):
        assert until(bob, "joined")["board"] is True
        assert until(bob, "wb_state")["strokes"][0][1] == "ana"


def test_without_a_data_folder_the_board_works_from_memory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("PTT_DATA_DIR", "")
    with TestClient(create_app(turn_limit=60)) as client:
        made = client.post("/meetings").json()
        code = made["code"]
        with client.websocket_connect(
            f"/ws/{code}?user=ana&token={made['token']}"
        ) as ana:
            ana.send_json({"type": "board", "on": True})
            until(ana, "board")
            ana.send_json(STROKE)
            assert until(ana, "wb_stroke")
    assert not (tmp_path / "data").exists()


def test_a_board_that_was_hidden_stays_hidden_after_a_restart_even_with_drawings(
    tmp_path: Path,
) -> None:
    with TestClient(create_app(turn_limit=60)) as first:
        made = first.post("/meetings").json()
        code = made["code"]
        with first.websocket_connect(
            f"/ws/{code}?user=ana&token={made['token']}"
        ) as ana:
            ana.send_json({"type": "board", "on": True})
            until(ana, "board")
            ana.send_json(STROKE)
            until(ana, "wb_stroke")
            ana.send_json({"type": "board", "on": False})
            until(ana, "board")
    with (
        TestClient(create_app(turn_limit=60)) as second,
        second.websocket_connect(f"/ws/{code}?user=bob") as bob,
    ):
        assert until(bob, "joined")["board"] is False
        assert until(bob, "wb_state")[
            "strokes"
        ]  # the drawing is still there, just not shown


def test_a_board_that_was_shown_comes_back_shown_even_when_empty(
    tmp_path: Path,
) -> None:
    with TestClient(create_app(turn_limit=60)) as first:
        made = first.post("/meetings").json()
        code = made["code"]
        with first.websocket_connect(
            f"/ws/{code}?user=ana&token={made['token']}"
        ) as ana:
            ana.send_json({"type": "board", "on": True})
            until(ana, "board")
    with (
        TestClient(create_app(turn_limit=60)) as second,
        second.websocket_connect(f"/ws/{code}?user=bob") as bob,
    ):
        assert until(bob, "joined")["board"] is True
