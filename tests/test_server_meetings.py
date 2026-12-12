"""Server: create a meeting, join it, creator becomes main moderator, appoint others."""

import re

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from ptt_call.protocol import NAME

Meeting = tuple[str, str]


def test_create_meeting_returns_code_and_secret_token(client: TestClient) -> None:
    res = client.post("/meetings")
    body = res.json()
    assert res.status_code == 200 and set(body) == {"code", "token"}
    assert re.fullmatch(NAME, body["code"]) and re.fullmatch(NAME, body["token"])


def test_joining_an_unknown_meeting_is_refused(client: TestClient) -> None:
    with (
        pytest.raises(WebSocketDisconnect) as err,
        client.websocket_connect("/ws/nope?user=ana") as ws,
    ):
        ws.receive_json()
    assert err.value.code == 4404


def test_wrong_creator_token_is_refused(client: TestClient, room: str) -> None:
    with (
        pytest.raises(WebSocketDisconnect) as err,
        client.websocket_connect(f"/ws/{room}?user=ana&token=wrong") as ws,
    ):
        ws.receive_json()
    assert err.value.code == 4403


def test_creator_joins_as_main_moderator(client: TestClient, meeting: Meeting) -> None:
    code, token = meeting
    with client.websocket_connect(f"/ws/{code}?user=ana&token={token}") as ana:
        assert ana.receive_json()["roles"] == {}
        role = ana.receive_json()
        assert (role["type"], role["roles"]) == ("role", {"ana": "main"})


def test_main_appoints_a_moderator_over_the_socket(
    client: TestClient, meeting: Meeting
) -> None:
    code, token = meeting
    with (
        client.websocket_connect(f"/ws/{code}?user=ana&token={token}") as ana,
        client.websocket_connect(f"/ws/{code}?user=bob") as bob,
    ):
        for _ in range(3):
            ana.receive_json()
        bob.receive_json()
        ana.send_json({"type": "appoint", "target": "bob"})
        expected = {"ana": "main", "bob": "moderator"}
        assert ana.receive_json()["roles"] == expected
        assert bob.receive_json()["roles"] == expected


def test_participant_cannot_appoint(client: TestClient, room: str) -> None:
    with (
        client.websocket_connect(f"/ws/{room}?user=bob") as bob,
        client.websocket_connect(f"/ws/{room}?user=cy"),
    ):
        for _ in range(2):
            bob.receive_json()
        bob.send_json({"type": "appoint", "target": "cy"})
        assert bob.receive_json()["type"] == "forbidden"


def test_appoint_without_a_target_is_an_error(
    client: TestClient, meeting: Meeting
) -> None:
    code, token = meeting
    with client.websocket_connect(f"/ws/{code}?user=ana&token={token}") as ana:
        for _ in range(2):
            ana.receive_json()
        ana.send_json({"type": "appoint"})
        assert ana.receive_json() == {"type": "error"}


def test_main_revokes_a_moderator_over_the_socket(
    client: TestClient, meeting: Meeting
) -> None:
    code, token = meeting
    with (
        client.websocket_connect(f"/ws/{code}?user=ana&token={token}") as ana,
        client.websocket_connect(f"/ws/{code}?user=bob"),
    ):
        for _ in range(3):
            ana.receive_json()
        ana.send_json({"type": "appoint", "target": "bob"})
        ana.receive_json()
        ana.send_json({"type": "revoke", "target": "bob"})
        assert ana.receive_json()["roles"] == {"ana": "main"}
