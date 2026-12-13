"""Through the WebSocket: the bit goes in, the level comes out to everyone (ADR 0032)."""

import json

import pytest
from starlette.testclient import TestClient


def until(ws, kind: str) -> dict:  # type: ignore[no-untyped-def,type-arg]
    while (msg := ws.receive_json())["type"] != kind:
        pass
    return msg  # type: ignore[no-any-return]


def test_a_reported_bit_reaches_the_other_person_as_a_level(
    client: TestClient, room: str
) -> None:
    with (
        client.websocket_connect(f"/ws/{room}?user=ana") as ana,
        client.websocket_connect(f"/ws/{room}?user=bob") as bob,
    ):
        bob.send_json({"type": "sig", "q": 1})
        assert until(ana, "signal")["levels"] == {"bob": 2}


def test_a_newcomer_is_told_everyones_level_once_and_in_one_message(
    client: TestClient, room: str
) -> None:
    with client.websocket_connect(f"/ws/{room}?user=ana") as ana:
        ana.send_json({"type": "sig", "q": 0})
        until(ana, "signal")  # her own level has come back
        with client.websocket_connect(f"/ws/{room}?user=bob") as bob:
            assert until(bob, "signal")["levels"] == {"ana": 0}


def test_a_signal_message_is_tiny(client: TestClient, room: str) -> None:
    with client.websocket_connect(f"/ws/{room}?user=ana") as ana:
        ana.send_json({"type": "sig", "q": 1})
        assert len(json.dumps(until(ana, "signal"))) < 60


def test_the_heartbeat_alone_changes_nothing_for_anyone(
    client: TestClient, room: str
) -> None:
    with client.websocket_connect(f"/ws/{room}?user=ana") as ana:
        ana.send_json({"type": "sig", "q": 1})
        until(ana, "signal")
        for ping_id in range(3):
            ana.send_json({"type": "ping", "id": ping_id})
            assert ana.receive_json() == {
                "type": "pong",
                "id": ping_id,
            }  # only the pong: no signal message


@pytest.mark.parametrize("bad", [None, 2, -1, "good"])
def test_a_bit_must_be_zero_or_one(client: TestClient, room: str, bad: object) -> None:
    with client.websocket_connect(f"/ws/{room}?user=ana") as ana:
        ana.send_json({"type": "sig", "q": bad})
        assert until(ana, "error")["type"] == "error"


def test_the_session_tells_the_client_how_often_to_send_a_heartbeat(
    client: TestClient, room: str
) -> None:
    with client.websocket_connect(f"/ws/{room}?user=ana&session=1") as ana:
        assert until(ana, "session")["beat"] == 5.0


def test_the_heartbeat_period_can_be_changed_for_a_metered_link(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ptt_call.server import create_app

    monkeypatch.setenv("PTT_SIGNAL_EVERY", "12")
    with TestClient(create_app(turn_limit=60)) as client:
        code = client.post("/meetings").json()["code"]
        with client.websocket_connect(f"/ws/{code}?user=ana&session=1") as ana:
            assert until(ana, "session")["beat"] == 12.0
