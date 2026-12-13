"""Fixtures shared by the server-level tests."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from ptt_call.livekit_gate import Audio
from ptt_call.server import create_app
from tests.audio_support import CFG, FakeGate


@pytest.fixture(autouse=True)
def _data_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests never write into the project's own data/ folder."""
    monkeypatch.setenv("PTT_DATA_DIR", str(tmp_path / "data"))


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app(turn_limit=60)) as c:
        yield c


@pytest.fixture
def meeting(client: TestClient) -> tuple[str, str]:
    """(code, creator token) of a freshly created meeting."""
    body = client.post("/meetings").json()
    return body["code"], body["token"]


@pytest.fixture
def room(meeting: tuple[str, str]) -> str:
    return meeting[0]


@pytest.fixture
def gate() -> FakeGate:
    return FakeGate()


@pytest.fixture
def audio_client(gate: FakeGate) -> Iterator[TestClient]:
    """A client whose app has LiveKit 'configured' with a fake gate."""
    app = create_app(turn_limit=60)
    app.state.hub.audio = Audio(CFG, gate)
    with TestClient(app) as client:
        yield client
