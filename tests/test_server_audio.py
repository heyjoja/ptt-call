"""Server: credentials sent on join, the gate follows the floor, config from the environment."""

import pytest
from livekit import api
from starlette.testclient import TestClient

from ptt_call.livekit_gate import Audio
from ptt_call.server import create_app
from tests.audio_support import CFG, CREDENTIALS, NAMES, SECRET, FakeGate


def test_a_joiner_receives_credentials_that_cannot_speak(
    audio_client: TestClient,
) -> None:
    code = audio_client.post("/meetings").json()["code"]
    with audio_client.websocket_connect(f"/ws/{code}?user=bob") as bob:
        assert bob.receive_json()["type"] == "joined"
        msg = bob.receive_json()
    assert (msg["type"], msg["url"], msg["bitrate"]) == ("audio", CFG.url, 16_000)
    claims = api.TokenVerifier(CFG.key, SECRET).verify(msg["token"])
    assert claims.identity == "bob" and claims.video is not None
    assert claims.video.room == code
    assert claims.video.can_publish_sources == [
        "camera",
        "screen_share",
    ]  # no microphone until the floor is theirs (ADR 0069: the screen too)


def test_the_gate_follows_the_floor(audio_client: TestClient, gate: FakeGate) -> None:
    code = audio_client.post("/meetings").json()["code"]
    with audio_client.websocket_connect(f"/ws/{code}?user=ana") as ana:
        ana.receive_json(), ana.receive_json()  # joined, audio
        ana.send_json({"type": "take"})
        assert ana.receive_json()["type"] == "granted"
        ana.send_json({"type": "release"})
        assert ana.receive_json()["type"] == "released"
    assert gate.calls == [(code, "ana", True), (code, "ana", False)]


def test_without_credentials_there_is_no_audio_message(
    client: TestClient, room: str
) -> None:
    with client.websocket_connect(f"/ws/{room}?user=ana") as ana:
        ana.receive_json()
        ana.send_json({"type": "take"})
        assert ana.receive_json()["type"] == "granted"  # straight to the floor events


def test_the_app_reads_livekit_credentials_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in NAMES:
        monkeypatch.delenv(name, raising=False)
    assert create_app().state.hub.audio is None
    for name, value in zip(NAMES, CREDENTIALS, strict=True):
        monkeypatch.setenv(name, value)
    assert create_app().state.hub.audio.cfg == CFG


def test_shutting_down_closes_the_gate(gate: FakeGate) -> None:
    closed: list[bool] = []

    async def close() -> None:
        closed.append(True)

    gate.close = close  # type: ignore[method-assign]
    app = create_app(turn_limit=60)
    app.state.hub.audio = Audio(CFG, gate)
    with TestClient(app):
        pass
    assert closed == [True]
