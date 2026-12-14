"""Shapes and texts can be dragged; pen strokes and lines cannot (ADR 0083)."""

from pathlib import Path
from typing import Any

import pytest
from starlette.testclient import TestClient

from ptt_call.whiteboard import CIRCLE, LINE, RECT, TEXT, Draft, Whiteboard
from ptt_call.whiteboard_store import BoardStore

RECTANGLE = Draft(1, 4, (10, 10, 50, 40), kind=RECT)


def test_a_shape_slides_and_keeps_its_place_in_the_order() -> None:
    board = Whiteboard()
    first, second = board.add("ana", RECTANGLE), board.add("ana", RECTANGLE)
    assert first and second
    moved = board.move(first.id, 5, -3)
    assert moved and moved.points == (15, 7, 55, 37)
    assert [s.id for s in board.state()] == [first.id, second.id]


def test_a_text_and_a_circle_slide_too() -> None:
    board = Whiteboard()
    text = board.add("ana", Draft(1, 6, (100, 100), kind=TEXT, text="hi"))
    circle = board.add("ana", Draft(1, 4, (200, 200, 230, 200), kind=CIRCLE))
    assert text and circle
    assert (m := board.move(text.id, 20, 20)) and m.points == (120, 120)
    assert (m := board.move(circle.id, -10, 0)) and m.points == (190, 200, 220, 200)


@pytest.mark.parametrize(
    "draft", [Draft(1, 4, (1, 2, 3, 4)), Draft(1, 4, (0, 0, 9, 9), kind=LINE)]
)
def test_a_pen_stroke_and_a_line_do_not_slide(draft: Draft) -> None:
    board = Whiteboard()
    stroke = board.add("ana", draft)
    assert stroke and board.move(stroke.id, 5, 5) is None


def test_nothing_slides_off_the_plane_and_nothing_missing_slides() -> None:
    board = Whiteboard()
    stroke = board.add("ana", RECTANGLE)
    assert stroke and board.move(stroke.id, 10**6, 0) is None
    assert board.move(999, 1, 1) is None


def test_a_moved_shape_is_saved(tmp_path: Path) -> None:
    board = Whiteboard(BoardStore.at(tmp_path, "abc"))
    stroke = board.add("ana", RECTANGLE)
    assert stroke
    board.move(stroke.id, 5, 5)
    board.close()
    again = Whiteboard(BoardStore.at(tmp_path, "abc"))
    assert again.state()[0].points == (15, 15, 55, 45)
    again.close()


def until(ws: Any, kind: str) -> dict[str, Any]:
    while (msg := ws.receive_json())["type"] != kind:
        pass
    found: dict[str, Any] = msg
    return found


def test_everybody_sees_a_shape_slide_and_a_refusal_goes_only_to_the_sender(
    client: TestClient, meeting: tuple[str, str]
) -> None:
    code, token = meeting
    client.app.state.hub.get(code).board_on = True  # type: ignore[attr-defined]
    ana_url, bob_url = f"/ws/{code}?user=ana&token={token}", f"/ws/{code}?user=bob"
    with (
        client.websocket_connect(ana_url) as ana,
        client.websocket_connect(bob_url) as bob,
    ):
        ana.send_json(
            {
                "type": "wb_stroke",
                "points": [10, 10, 50, 40],
                "color": 1,
                "width": 4,
                "kind": 2,
            }
        )
        until(ana, "wb_stroke")
        ana.send_json({"type": "wb_move", "id": 1, "dx": 5, "dy": -3})
        for ws in (ana, bob):
            assert until(ws, "wb_move")["points"] == [15, 7, 55, 37]
        bob.send_json(
            {"type": "wb_move", "id": 1, "dx": 200000, "dy": 0}
        )  # off the plane
        assert until(bob, "wb_move")["points"] == [
            15,
            7,
            55,
            37,
        ]  # told where it really is
