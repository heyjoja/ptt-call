"""Snapshots of the spotlight are kept in the meeting's own folder (ADR 0063)."""

import base64
from pathlib import Path

import pytest
from starlette.testclient import TestClient

from ptt_call.server import create_app
from ptt_call.snapshots import Snapshots

JPEG = base64.b64encode(b"\xff\xd8\xff\xe0" + b"x" * 100).decode()


def test_a_jpeg_is_saved_in_the_folder(tmp_path: Path) -> None:
    name = Snapshots(tmp_path / "snapshots").save("ana", JPEG, 10.0)
    assert name and (tmp_path / "snapshots" / name).read_bytes().startswith(
        b"\xff\xd8\xff"
    )


@pytest.mark.parametrize(
    "data", ["not base64!!", base64.b64encode(b"GIF89a....").decode(), ""]
)
def test_what_is_not_a_jpeg_is_refused(tmp_path: Path, data: str) -> None:
    assert Snapshots(tmp_path).save("ana", data, 10.0) is None
    assert list(tmp_path.iterdir()) == []


def test_too_big_or_too_soon_or_without_a_folder_is_refused(tmp_path: Path) -> None:
    big = base64.b64encode(b"\xff\xd8\xff" + b"x" * 2_000_000).decode()
    shots = Snapshots(tmp_path)
    assert shots.save("ana", big, 10.0) is None
    assert shots.save("ana", JPEG, 10.0) is not None
    assert (
        shots.save("ana", JPEG, 10.5) is None
    )  # one person, two pictures in half a second
    assert shots.save("bob", JPEG, 10.5) is not None  # another person is not held back
    assert Snapshots(None).save("ana", JPEG, 10.0) is None


def meeting(client: TestClient) -> str:
    return str(client.post("/meetings").json()["code"])


def test_everybody_hears_who_took_a_snapshot_and_of_whom(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PTT_DATA_DIR", str(tmp_path))
    with TestClient(create_app(turn_limit=60)) as client:
        code = meeting(client)
        with client.websocket_connect(f"/ws/{code}?user=ana") as ana:
            ana.receive_json()
            with client.websocket_connect(f"/ws/{code}?user=bob") as bob:
                bob.receive_json(), ana.receive_json()  # bob's join, seen by both
                ana.send_json({"type": "snapshot", "image": JPEG, "target": "bob"})
                for heard in (ana.receive_json(), bob.receive_json()):
                    assert (heard["type"], heard["user"], heard["of"]) == (
                        "snapshot",
                        "ana",
                        "bob",
                    )
                    assert (tmp_path / code / "snapshots" / heard["name"]).exists()


def test_a_refused_snapshot_is_told_only_to_the_one_who_sent_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PTT_DATA_DIR", str(tmp_path))
    with TestClient(create_app(turn_limit=60)) as client:
        code = meeting(client)
        with client.websocket_connect(f"/ws/{code}?user=ana") as ana:
            ana.receive_json()
            ana.send_json({"type": "snapshot", "image": "AAAA", "target": "nobody"})
            assert ana.receive_json() == {"type": "snapshot", "name": None}
