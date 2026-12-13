"""Only a moderator shows the whiteboard; hidden, nothing is drawn (ADR 0047)."""

from starlette.testclient import TestClient

from tests.test_server_board import STROKE, until


def test_the_board_starts_hidden_and_a_moderator_shows_and_hides_it_for_everybody(
    client: TestClient, meeting: tuple[str, str]
) -> None:
    code, token = meeting
    with (
        client.websocket_connect(f"/ws/{code}?user=ana&token={token}") as ana,
        client.websocket_connect(f"/ws/{code}?user=bob") as bob,
    ):
        assert until(ana, "joined")["board"] is False
        ana.send_json({"type": "board", "on": True})
        assert until(bob, "board")["board"] is True
        ana.send_json({"type": "board", "on": False})
        assert until(bob, "board")["board"] is False


def test_a_participant_cannot_show_the_board(
    client: TestClient, meeting: tuple[str, str]
) -> None:
    with client.websocket_connect(f"/ws/{meeting[0]}?user=bob") as bob:
        bob.send_json({"type": "board", "on": True})
        assert until(bob, "forbidden")


def test_a_hidden_board_ignores_drawing_and_keeps_what_was_drawn(
    client: TestClient, meeting: tuple[str, str]
) -> None:
    code, token = meeting
    with client.websocket_connect(f"/ws/{code}?user=ana&token={token}") as ana:
        ana.send_json(STROKE)  # hidden: dropped
        ana.send_json({"type": "board", "on": True})
        until(ana, "board")
        ana.send_json(STROKE)
        assert until(ana, "wb_stroke")["stroke"][0] == 1


def test_a_stroke_survives_hiding_the_board(
    client: TestClient, meeting: tuple[str, str]
) -> None:
    code, token = meeting
    with client.websocket_connect(f"/ws/{code}?user=ana&token={token}") as ana:
        ana.send_json({"type": "board", "on": True})
        until(ana, "board")
        ana.send_json(STROKE)
        until(ana, "wb_stroke")
        ana.send_json({"type": "board", "on": False})
        until(ana, "board")
        with client.websocket_connect(f"/ws/{code}?user=bob") as bob:
            assert until(bob, "wb_state")["strokes"][0][1] == "ana"
