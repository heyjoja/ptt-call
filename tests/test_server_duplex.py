from starlette.testclient import TestClient


def test_the_main_moderator_opens_the_conversation_for_everyone(
    client: TestClient,
) -> None:
    created = client.post("/meetings").json()
    code = created["code"]
    with (
        client.websocket_connect(
            f"/ws/{code}?user=ana&token={created['token']}"
        ) as ana,
        client.websocket_connect(f"/ws/{code}?user=bob") as bob,
    ):
        for box in (
            ana,
            ana,
            bob,
        ):  # joined x2 for ana (her own and bob's), joined for bob
            box.receive_json()
        ana.send_json({"type": "duplex", "on": True})
        for box in (ana, bob):
            while (msg := box.receive_json())["type"] != "duplex":
                pass
            assert msg["duplex"] is True


def test_a_duplex_message_without_on_is_refused(client: TestClient, room: str) -> None:
    with client.websocket_connect(f"/ws/{room}?user=ana") as ana:
        ana.receive_json()
        ana.send_json({"type": "duplex"})
        assert ana.receive_json()["type"] == "error"
