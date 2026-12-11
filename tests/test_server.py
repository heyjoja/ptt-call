from collections.abc import Iterator

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from ptt_call.server import create_app


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app(turn_limit=60)) as c:
        yield c


def test_two_clients_see_floor_lock(client: TestClient) -> None:
    with (
        client.websocket_connect("/ws/r1?user=ana") as ana,
        client.websocket_connect("/ws/r1?user=bob") as bob,
    ):
        assert ana.receive_json()["type"] == "joined"
        assert ana.receive_json()["members"] == ["ana", "bob"]
        assert bob.receive_json()["members"] == ["ana", "bob"]
        ana.send_json({"type": "take"})
        assert ana.receive_json()["type"] == "granted"
        assert bob.receive_json()["holder"] == "ana"
        bob.send_json({"type": "take"})
        assert bob.receive_json()["type"] == "denied"
        bob.send_json({"type": "queue"})
        assert bob.receive_json()["type"] == "queued"
        assert ana.receive_json()["type"] == "queued"


def test_disconnect_releases_floor(client: TestClient) -> None:
    with client.websocket_connect("/ws/r1?user=bob") as bob:
        bob.receive_json()
        with client.websocket_connect("/ws/r1?user=ana") as ana:
            ana.receive_json()
            ana.send_json({"type": "take"})
            assert ana.receive_json()["type"] == "granted"
        msgs = [bob.receive_json()["type"] for _ in range(4)]
        assert msgs == ["joined", "granted", "left", "released"]


def test_invalid_message_gets_error_and_connection_survives(client: TestClient) -> None:
    with client.websocket_connect("/ws/r1?user=ana") as ana:
        ana.receive_json()
        ana.send_json({"type": "shout"})
        assert ana.receive_json() == {"type": "error"}
        ana.send_json({"type": "take"})
        assert ana.receive_json()["type"] == "granted"


def test_duplicate_user_is_closed(client: TestClient) -> None:
    with client.websocket_connect("/ws/r1?user=ana") as ana:
        ana.receive_json()
        with client.websocket_connect("/ws/r1?user=ana") as dup:
            with pytest.raises(WebSocketDisconnect) as err:
                dup.receive_json()
            assert err.value.code == 4409


@pytest.mark.parametrize("url", ["/ws/r1?user=", "/ws/r1?user=a b", "/ws/r1"])
def test_bad_user_is_rejected(client: TestClient, url: str) -> None:
    with pytest.raises(WebSocketDisconnect), client.websocket_connect(url):
        pass


def test_index_page_is_served(client: TestClient) -> None:
    res = client.get("/")
    assert res.status_code == 200
    assert "text/html" in res.headers["content-type"]


def test_two_people_connect_and_see_each_other(client: TestClient) -> None:
    with (
        client.websocket_connect("/ws/r1?user=ana") as ana,
        client.websocket_connect("/ws/r1?user=bob") as bob,
    ):
        first = ana.receive_json()
        assert (first["type"], first["holder"], first["members"]) == (
            "joined",
            None,
            ["ana"],
        )
        assert ana.receive_json()["members"] == ["ana", "bob"]
        assert bob.receive_json()["members"] == ["ana", "bob"]


def test_rooms_are_isolated(client: TestClient) -> None:
    with (
        client.websocket_connect("/ws/r1?user=ana") as ana,
        client.websocket_connect("/ws/r2?user=bob") as bob,
    ):
        ana.receive_json()
        bob.receive_json()
        ana.send_json({"type": "take"})
        assert ana.receive_json()["type"] == "granted"
        bob.send_json({"type": "take"})
        assert bob.receive_json()["type"] == "granted"


def test_beat_message_is_accepted_silently(client: TestClient) -> None:
    with client.websocket_connect("/ws/r1?user=ana") as ana:
        ana.receive_json()
        ana.send_json({"type": "take"})
        assert ana.receive_json()["type"] == "granted"
        ana.send_json({"type": "beat"})
        ana.send_json({"type": "release"})
        assert ana.receive_json()["type"] == "released"
