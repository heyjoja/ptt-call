"""Server: ending a meeting over the socket, and the idle limit from the environment (ADR 0014)."""

import asyncio
import time
from collections.abc import Callable, Iterator
from contextlib import ExitStack

import pytest
from starlette.testclient import TestClient
from starlette.testclient import WebSocketTestSession as Socket
from starlette.websockets import WebSocketDisconnect

from ptt_call.server import create_app
from tests.audio_support import FakeGate

Meeting = tuple[str, str]


@pytest.fixture
def pair(client: TestClient, meeting: Meeting) -> Iterator[tuple[Socket, Socket]]:
    """ana (creator, main moderator) and bob in the same meeting, inboxes drained."""
    code, token = meeting
    with ExitStack() as stack:
        ana = stack.enter_context(
            client.websocket_connect(f"/ws/{code}?user=ana&token={token}")
        )
        bob = stack.enter_context(client.websocket_connect(f"/ws/{code}?user=bob"))
        for _ in range(3):
            ana.receive_json()
        bob.receive_json()
        yield ana, bob


def test_the_creator_ends_the_meeting_for_everyone(pair: tuple[Socket, Socket]) -> None:
    ana, bob = pair
    ana.send_json({"type": "end"})
    assert ana.receive_json()["type"] == "ended"
    assert bob.receive_json()["type"] == "ended"
    with pytest.raises(WebSocketDisconnect) as err:
        bob.receive_json()  # the server closes every connection after announcing it
    assert err.value.code == 4410


def test_the_link_of_an_ended_meeting_is_dead(
    pair: tuple[Socket, Socket], client: TestClient, room: str
) -> None:
    pair[0].send_json({"type": "end"})
    assert pair[1].receive_json()["type"] == "ended"
    with (
        pytest.raises(WebSocketDisconnect) as late,
        client.websocket_connect(f"/ws/{room}?user=zed") as zed,
    ):
        zed.receive_json()
    assert late.value.code == 4404


def test_a_participant_cannot_end_the_meeting(client: TestClient, room: str) -> None:
    with client.websocket_connect(f"/ws/{room}?user=bob") as bob:
        bob.receive_json()
        bob.send_json({"type": "end"})
        assert bob.receive_json()["type"] == "forbidden"
        bob.send_json({"type": "take"})
        assert bob.receive_json()["type"] == "granted"  # still alive


def wait_for(condition: Callable[[], bool], seconds: float = 2.0) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline and not condition():
        time.sleep(0.05)
    return condition()


def test_ending_closes_the_livekit_room(
    audio_client: TestClient, gate: FakeGate
) -> None:
    body = audio_client.post("/meetings").json()
    code, token = body["code"], body["token"]
    with audio_client.websocket_connect(f"/ws/{code}?user=ana&token={token}") as ana:
        for _ in range(3):
            ana.receive_json()  # joined, role, audio
        ana.send_json({"type": "end"})
        assert ana.receive_json()["type"] == "ended"
    hub = audio_client.app.state.hub  # type: ignore[attr-defined]
    asyncio.run(
        hub.tick(time.monotonic())
    )  # the app's own ticker does this every 0.5 s
    assert wait_for(lambda: gate.deleted == [code])


def test_the_empty_limit_comes_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("PTT_EMPTY_LIMIT", raising=False)
    assert create_app().state.hub.empty_limit == 120
    monkeypatch.setenv("PTT_EMPTY_LIMIT", "7")
    assert create_app().state.hub.empty_limit == 7
