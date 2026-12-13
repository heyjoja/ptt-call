from starlette.testclient import TestClient


def test_a_ping_gets_a_pong_so_a_quiet_client_can_tell_the_link_is_alive(
    client: TestClient, room: str
) -> None:
    with client.websocket_connect(f"/ws/{room}?user=bob") as bob:
        assert bob.receive_json()["type"] == "joined"
        bob.send_json({"type": "ping"})
        assert bob.receive_json()["type"] == "pong"
