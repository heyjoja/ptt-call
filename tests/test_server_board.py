"""Through the WebSocket: strokes, erasing and mice reach the right people (ADR 0044)."""

from typing import Any

import pytest
from starlette.testclient import TestClient

Msg = dict[str, Any]
STROKE = {"type": "wb_stroke", "points": [10, 20, 30, 40], "color": 3, "width": 5}


@pytest.fixture
def room(client: TestClient, meeting: tuple[str, str]) -> str:
    client.app.state.hub.get(meeting[0]).board_on = True  # type: ignore[attr-defined]
    return meeting[0]


def until(ws: Any, kind: str) -> Msg:
    while (msg := ws.receive_json())["type"] != kind:
        pass
    msg_: Msg = msg
    return msg_


def two(client: TestClient, room: str) -> Any:
    from contextlib import ExitStack

    stack = ExitStack()
    ana = stack.enter_context(client.websocket_connect(f"/ws/{room}?user=ana"))
    bob = stack.enter_context(client.websocket_connect(f"/ws/{room}?user=bob"))
    return stack, ana, bob


def test_a_finished_stroke_goes_to_everybody_with_its_author_and_id(
    client: TestClient, room: str
) -> None:
    stack, ana, bob = two(client, room)
    with stack:
        ana.send_json({**STROKE, "user": "bob"})  # a spoofed author is ignored
        for ws in (ana, bob):
            assert until(ws, "wb_stroke")["stroke"] == [
                1,
                "ana",
                3,
                5,
                [10, 20, 30, 40],
                0,
                "",
            ]


def test_live_pieces_and_mice_go_to_the_others_not_back(
    client: TestClient, room: str
) -> None:
    stack, ana, bob = two(client, room)
    with stack:
        ana.send_json({"type": "wb_pts", "points": [1, 2], "color": 2, "width": 3})
        assert until(bob, "wb_pts") == {
            "type": "wb_pts",
            "user": "ana",
            "points": [1, 2],
            "color": 2,
            "width": 3,
        }
        ana.send_json({"type": "ping", "id": 1})
        heard = []
        while (msg := ana.receive_json())["type"] != "pong":
            heard.append(msg["type"])
        assert "wb_pts" not in heard  # nothing came back to the one who drew
        ana.send_json({"type": "cursor", "x": 5, "y": 6})
        assert until(bob, "cursor") == {"type": "cursor", "user": "ana", "x": 5, "y": 6}


def test_a_mouse_faster_than_every_25_ms_is_dropped(
    client: TestClient, room: str
) -> None:
    stack, ana, bob = two(client, room)
    with stack:
        for x in (1, 2, 3):
            ana.send_json({"type": "cursor", "x": x, "y": 1})
        ana.send_json(STROKE)
        seen = []
        while (msg := bob.receive_json())["type"] != "wb_stroke":
            if msg["type"] == "cursor":
                seen.append(msg["x"])
        assert seen == [1]


def test_somebody_who_arrives_gets_the_whole_board_once(
    client: TestClient, room: str
) -> None:
    with client.websocket_connect(f"/ws/{room}?user=ana") as ana:
        ana.send_json(STROKE)
        until(ana, "wb_stroke")
        with client.websocket_connect(f"/ws/{room}?user=bob") as bob:
            assert until(bob, "wb_state")["strokes"] == [
                [1, "ana", 3, 5, [10, 20, 30, 40], 0, ""]
            ]


def test_erase_and_undo_tell_everybody(client: TestClient, room: str) -> None:
    stack, ana, bob = two(client, room)
    with stack:
        ana.send_json(STROKE)
        bob.send_json(STROKE)
        until(ana, "wb_stroke"), until(ana, "wb_stroke")
        bob.send_json({"type": "wb_erase", "id": 1})
        assert until(ana, "wb_erase")["id"] == 1
        bob.send_json({"type": "wb_undo"})
        assert until(ana, "wb_erase")["id"] == 2


@pytest.mark.parametrize(
    "bad",
    [
        {"type": "wb_stroke", "points": [1, 2, 3], "color": 1, "width": 1},  # odd
        {"type": "wb_stroke", "points": [], "color": 1, "width": 1},
        {"type": "wb_stroke", "points": [1, 2], "color": 8, "width": 1},
        {"type": "wb_stroke", "points": [1, 2], "color": 1, "width": 25},
        {"type": "wb_stroke", "points": [1, 2], "color": 1},  # no width
        {"type": "wb_stroke", "points": [1, 100001], "color": 1, "width": 1},
        {"type": "wb_stroke", "points": [0, 0] * 600, "color": 1, "width": 1},
        {"type": "wb_erase"},
        {"type": "cursor", "x": 1},
        {"type": "cursor", "x": 1, "y": 100001},
    ],
)
def test_bad_board_messages_get_an_error_and_change_nothing(
    client: TestClient, room: str, bad: Msg
) -> None:
    with client.websocket_connect(f"/ws/{room}?user=ana") as ana:
        ana.send_json(bad)
        assert until(ana, "error")
        ana.send_json(STROKE)
        assert until(ana, "wb_stroke")["stroke"][0] == 1  # the board is still empty


def test_a_full_board_says_so_to_the_one_who_drew(
    client: TestClient, room: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ptt_call import whiteboard

    monkeypatch.setattr(whiteboard, "MAX_STROKES", 1)
    stack, ana, bob = two(client, room)
    with stack:
        ana.send_json(STROKE)
        until(bob, "wb_stroke")
        bob.send_json(STROKE)
        assert until(bob, "wb_full")


def test_a_stroke_can_be_far_from_the_origin_and_negative(
    client: TestClient, room: str
) -> None:
    with client.websocket_connect(f"/ws/{room}?user=ana") as ana:
        ana.send_json({**STROKE, "points": [-5000, 70000, -4990, 70010]})
        assert until(ana, "wb_stroke")["stroke"][4] == [-5000, 70000, -4990, 70010]


def test_a_shape_and_a_text_are_strokes_with_a_kind(
    client: TestClient, room: str
) -> None:
    stack, ana, bob = two(client, room)
    with stack:
        ana.send_json(
            {**STROKE, "kind": 3}
        )  # a circle: its centre and a point of its edge
        ana.send_json({**STROKE, "kind": 4, "points": [5, 6], "words": "hola"})
        shape, text = (
            until(bob, "wb_stroke")["stroke"],
            until(bob, "wb_stroke")["stroke"],
        )
    assert shape[4:] == [[10, 20, 30, 40], 3, ""]
    assert text[4:] == [[5, 6], 4, "hola"]


@pytest.mark.parametrize(
    "bad",
    [
        {"kind": 9},  # no such kind
        {"kind": 1, "points": [1, 2, 3, 4, 5, 6]},  # a line has two ends
        {"kind": 4, "points": [1, 2]},  # a text needs its words
        {"kind": 4, "points": [1, 2], "words": "x" * 201},  # and not a book
        {"kind": 4, "points": [1, 2, 3, 4], "text": "hi"},  # and one place
        {"words": "words on a pen stroke"},  # a plain stroke has no text
    ],
)
def test_malformed_shapes_and_texts_are_refused(
    client: TestClient, room: str, bad: Msg
) -> None:
    stack, ana, _bob = two(client, room)
    with stack:
        ana.send_json({**STROKE, **bad})
        while (msg := ana.receive_json())["type"] not in ("error", "wb_stroke"):
            pass  # the answer is an error, or (wrongly) the stroke itself
        assert msg["type"] == "error"
