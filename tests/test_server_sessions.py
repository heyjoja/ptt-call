"""Server: resume tokens over real sockets (ADR 0017)."""

import asyncio
import time
from collections.abc import Callable

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from ptt_call.server import create_app

Meeting = tuple[str, str]


def url(code: str, user: str, **query: str) -> str:
    extra = "".join(f"&{key}={value}" for key, value in query.items())
    return f"/ws/{code}?user={user}{extra}"


def wait_for(condition: Callable[[], bool], seconds: float = 2.0) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline and not condition():
        time.sleep(0.05)
    return condition()


def resume_token(ws: object) -> str:
    """Read messages until the private `session` one arrives and return its token."""
    for _ in range(6):
        msg = ws.receive_json()  # type: ignore[attr-defined]
        if msg["type"] == "session":
            return str(msg["resume"])
    raise AssertionError("no session message")


def test_a_session_client_receives_a_resume_token_and_the_grace_period(
    client: TestClient, room: str
) -> None:
    with client.websocket_connect(url(room, "bob", session="1")) as bob:
        assert bob.receive_json()["type"] == "joined"
        msg = bob.receive_json()
    assert msg["type"] == "session" and len(msg["resume"]) >= 20 and msg["grace"] == 15


def test_a_client_without_sessions_is_removed_the_moment_it_leaves(
    client: TestClient, room: str
) -> None:
    members = client.app.state.hub.rooms[room].members  # type: ignore[attr-defined]
    with client.websocket_connect(url(room, "bob")) as bob:
        bob.receive_json()
    assert wait_for(lambda: "bob" not in members)


def test_a_dropped_client_resumes_with_its_role_and_nobody_sees_it_leave(
    client: TestClient, meeting: Meeting
) -> None:
    code, token = meeting
    with client.websocket_connect(url(code, "ana", token=token, session="1")) as ana:
        resume_token(ana)
        with client.websocket_connect(url(code, "bob", session="1")) as bob:
            bob_session = resume_token(bob)
            ana.receive_json()  # bob joined
            ana.send_json({"type": "appoint", "target": "bob"})
            ana.receive_json(), bob.receive_json()  # role change reaches both
        members = client.app.state.hub.rooms[code].members  # type: ignore[attr-defined]
        assert "bob" in members  # dropped, but still in the meeting
        with client.websocket_connect(
            url(code, "bob", resume=bob_session, session="1")
        ) as again:
            back = again.receive_json()
            assert (back["type"], back["roles"]["bob"]) == ("resumed", "moderator")
            assert ana.receive_json()["type"] == "resumed"  # never a `left` in between


@pytest.mark.parametrize("stolen", [False, True])
def test_resuming_with_an_unknown_token_or_someone_elses_is_refused(
    client: TestClient, room: str, stolen: bool
) -> None:
    with client.websocket_connect(url(room, "bob", session="1")) as bob:
        who, token = (
            ("cy", resume_token(bob)) if stolen else ("bob", "not-a-real-token")
        )
        with (
            pytest.raises(WebSocketDisconnect) as err,
            client.websocket_connect(url(room, who, resume=token)) as other,
        ):
            other.receive_json()
    assert err.value.code == 4412


def test_a_second_connection_with_the_same_session_replaces_the_first(
    client: TestClient, room: str
) -> None:
    with client.websocket_connect(url(room, "bob", session="1")) as first:
        token = resume_token(first)
        with client.websocket_connect(
            url(room, "bob", resume=token, session="1")
        ) as second:
            assert second.receive_json()["type"] == "resumed"
            with pytest.raises(WebSocketDisconnect) as err:
                first.receive_json()
            assert err.value.code == 4411


def test_a_member_who_does_not_come_back_is_removed_and_the_token_stops_working(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "PTT_DATA_DIR", ""
    )  # in memory only; with a data folder the token keeps working (ADR 0030)
    with TestClient(create_app(turn_limit=60)) as client:
        room = client.post("/meetings").json()["code"]
        _the_token_stops_working(client, room)


def _the_token_stops_working(client: TestClient, room: str) -> None:
    hub = client.app.state.hub  # type: ignore[attr-defined]
    with client.websocket_connect(url(room, "bob", session="1")) as bob:
        token = resume_token(bob)
    assert "bob" in hub.rooms[room].members
    asyncio.run(hub.tick(time.monotonic() + 100))  # well past the grace period
    assert "bob" not in hub.rooms[room].members
    with (
        pytest.raises(WebSocketDisconnect) as err,
        client.websocket_connect(url(room, "bob", resume=token)) as late,
    ):
        late.receive_json()
    assert err.value.code == 4412
