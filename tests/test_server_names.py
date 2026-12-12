"""Server: real names join; anything refused says why instead of a bare 403 (ADR 0018)."""

from urllib.parse import quote

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect


def url(code: str, user: str, **query: str) -> str:
    extra = "".join(f"&{key}={quote(value)}" for key, value in query.items())
    return f"/ws/{code}?user={quote(user)}{extra}"


def refused_with(client: TestClient, path: str) -> int:
    with (
        pytest.raises(WebSocketDisconnect) as err,
        client.websocket_connect(path) as ws,
    ):
        ws.receive_json()
    return int(err.value.code)


@pytest.mark.parametrize("name", ["Juan Pérez", "María José", "李雷", "O'Brien"])
def test_a_real_name_joins_and_appears_in_the_list(
    client: TestClient, room: str, name: str
) -> None:
    with client.websocket_connect(url(room, name)) as ws:
        assert ws.receive_json()["members"] == [name]


def test_a_name_typed_with_spaces_around_it_is_tidied(
    client: TestClient, room: str
) -> None:
    with client.websocket_connect(url(room, "  Juan Pérez ")) as ws:
        assert ws.receive_json()["members"] == ["Juan Pérez"]


def test_moderation_works_on_names_with_spaces(
    client: TestClient, meeting: tuple[str, str]
) -> None:
    code, token = meeting
    with (
        client.websocket_connect(url(code, "Ana", token=token)) as ana,
        client.websocket_connect(url(code, "Juan Pérez")) as juan,
    ):
        for _ in range(3):
            ana.receive_json()
        juan.receive_json()
        ana.send_json({"type": "appoint", "target": "Juan Pérez"})
        assert ana.receive_json()["roles"]["Juan Pérez"] == "moderator"
        assert juan.receive_json()["roles"]["Juan Pérez"] == "moderator"


@pytest.mark.parametrize("name", ["", "<b>", "x" * 40, "a/b"])
def test_an_invalid_name_is_refused_with_a_reason_code_not_a_bare_403(
    client: TestClient, room: str, name: str
) -> None:
    assert refused_with(client, url(room, name)) == 4400


def test_a_missing_name_is_refused_the_same_way(client: TestClient, room: str) -> None:
    assert refused_with(client, f"/ws/{room}") == 4400


def test_other_bad_parameters_also_get_a_reason(client: TestClient, room: str) -> None:
    assert refused_with(client, url(room, "bob", token="not a token")) == 4403
    assert (
        refused_with(client, url(room, "bob", token="ñandú ✓")) == 4403
    )  # non-ASCII must not crash the check
    assert refused_with(client, url(room, "bob", resume="not a token")) == 4412
    assert refused_with(client, url("no such meeting", "bob")) == 4404
