"""Through the real WebSocket: a restarted server gives people their place back, and only to them (ADR 0030)."""

import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect, WebSocketState  # noqa: F401

from ptt_call.server import create_app

Msg = dict[str, Any]


@pytest.fixture(autouse=True)
def data_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("PTT_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("PTT_GRACE_LIMIT", "0.3")
    return tmp_path / "data"


@contextmanager
def server() -> Iterator[TestClient]:
    """One run of the app; leaving the block is the 'restart' (a new call is a fresh process)."""
    with TestClient(create_app(turn_limit=60)) as client:
        yield client


def until(ws: Any, kind: str) -> Msg:
    while (msg := ws.receive_json())["type"] != kind:
        pass
    msg_: Msg = msg
    return msg_


def start_meeting(client: TestClient) -> tuple[str, dict[str, str]]:
    """ana creates it, bob joins and is made a moderator, bob raises a hand in open mode. Returns the resume tokens."""
    made = client.post("/meetings").json()
    code, tokens = made["code"], {}
    with (
        client.websocket_connect(
            f"/ws/{code}?user=ana&token={made['token']}&session=1"
        ) as ana,
        client.websocket_connect(f"/ws/{code}?user=bob&session=1") as bob,
    ):
        tokens["ana"], tokens["bob"] = (
            until(ana, "session")["resume"],
            until(bob, "session")["resume"],
        )
        ana.send_json({"type": "appoint", "target": "bob"})
        until(bob, "role")
        ana.send_json({"type": "duplex", "on": True})
        until(bob, "duplex")
        bob.send_json({"type": "queue"})
        until(ana, "queued")
    return code, tokens


def test_after_a_restart_the_moderator_comes_back_with_the_meeting_as_it_was() -> None:
    with server() as first:
        code, tokens = start_meeting(first)
    with (
        server() as second,
        second.websocket_connect(f"/ws/{code}?user=ana&resume={tokens['ana']}") as ana,
    ):
        back = until(ana, "resumed")
        assert (
            back["roles"]["ana"] == "main"
            and back["duplex"] is True
            and back["queue"] == ["bob"]
        )
        assert back["limits"] == {"turn": 60, "claim": 7}


def test_an_appointed_moderator_gets_their_role_back_with_their_token() -> None:
    with server() as first:
        code, tokens = start_meeting(first)
    with (
        server() as second,
        second.websocket_connect(f"/ws/{code}?user=bob&resume={tokens['bob']}") as bob,
    ):
        assert until(bob, "resumed")["roles"]["bob"] == "moderator"


def test_a_stranger_cannot_take_a_name_that_is_waiting_for_its_owner() -> None:
    with server() as first:
        code, _ = start_meeting(first)
    with (
        server() as second,
        second.websocket_connect(f"/ws/{code}?user=bob") as stranger,
    ):
        with pytest.raises(WebSocketDisconnect) as closed:
            stranger.receive_json()
        assert closed.value.code == 4409  # name taken


def test_a_wrong_token_is_refused_after_a_restart() -> None:
    with server() as first:
        code, _ = start_meeting(first)
    with (
        server() as second,
        second.websocket_connect(f"/ws/{code}?user=ana&resume=guess") as ana,
    ):
        with pytest.raises(WebSocketDisconnect) as closed:
            ana.receive_json()
        assert closed.value.code == 4412


def test_the_creator_token_still_works_after_a_restart() -> None:
    with server() as first:
        made = first.post("/meetings").json()
        with first.websocket_connect(
            f"/ws/{made['code']}?user=ana&token={made['token']}"
        ) as ana:
            until(ana, "joined")
    with (
        server() as second,
        second.websocket_connect(
            f"/ws/{made['code']}?user=ana2&token={made['token']}"
        ) as ana,
    ):
        assert until(ana, "role")["roles"] == {"ana2": "main"}


def test_someone_who_left_for_good_returns_with_their_token_and_their_role() -> None:
    with server() as client:
        code, tokens = start_meeting(
            client
        )  # both disconnected: the grace period (0.3 s) will pass
        time.sleep(1.5)
        with client.websocket_connect(
            f"/ws/{code}?user=bob&resume={tokens['bob']}"
        ) as bob:
            assert until(bob, "resumed")["roles"]["bob"] == "moderator"


def test_a_stranger_who_takes_a_free_name_does_not_inherit_its_role() -> None:
    with server() as client:
        code, _ = start_meeting(client)
        time.sleep(1.5)
        with client.websocket_connect(f"/ws/{code}?user=bob") as stranger:
            assert until(stranger, "joined")["roles"] == {}
