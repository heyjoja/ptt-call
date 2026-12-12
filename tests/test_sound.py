"""The join sound is a tiny Opus file with an MP3 fallback, both served by the app."""

from pathlib import Path

import pytest
from starlette.testclient import TestClient

SOUND = Path(__file__).parent.parent / "src" / "ptt_call" / "static" / "sound"
LIMITS = {
    "radio.ogg": 4_000,
    "radio.mp3": 6_000,
}  # bytes: the whole point is to be tiny


@pytest.mark.parametrize("name", LIMITS)
def test_the_join_sound_is_tiny(name: str) -> None:
    assert 0 < (SOUND / name).stat().st_size <= LIMITS[name]


def test_the_primary_file_is_opus_in_ogg() -> None:
    head = (SOUND / "radio.ogg").read_bytes()[:64]
    assert head.startswith(b"OggS") and b"OpusHead" in head


def test_the_sound_is_served(client: TestClient) -> None:
    response = client.get("/static/sound/radio.ogg")
    assert response.status_code == 200 and response.headers["content-type"].startswith(
        ("audio/ogg", "application/ogg")
    )
