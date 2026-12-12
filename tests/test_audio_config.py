"""LiveKit configuration and access tokens (ADR 0011)."""

import jwt
import pytest
from livekit import api

from ptt_call.audio_config import AudioConfig, mint_token
from tests.audio_support import CFG, CREDENTIALS, NAMES, SECRET


def test_from_env_reads_the_three_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in zip(NAMES, CREDENTIALS, strict=True):
        monkeypatch.setenv(name, value)
    assert AudioConfig.from_env() == CFG


@pytest.mark.parametrize("missing", NAMES)
def test_from_env_is_none_unless_all_three_are_set(
    monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    for name, value in zip(NAMES, CREDENTIALS, strict=True):
        monkeypatch.setenv(name, value)
    monkeypatch.delenv(missing)
    assert AudioConfig.from_env() is None


def test_token_only_lets_the_user_listen() -> None:
    claims = api.TokenVerifier("devkey", SECRET).verify(mint_token(CFG, "room1", "bob"))
    assert claims.identity == "bob" and claims.video is not None
    grants = claims.video
    assert (grants.room_join, grants.room) == (True, "room1")
    assert grants.can_subscribe is True
    assert grants.can_publish is False and grants.can_publish_data is False


def test_token_expires_in_about_an_hour() -> None:
    payload = jwt.decode(mint_token(CFG, "r", "bob"), SECRET, algorithms=["HS256"])
    assert 3500 <= payload["exp"] - payload["nbf"] <= 3700


def with_livekit(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in zip(NAMES, CREDENTIALS, strict=True):
        monkeypatch.setenv(name, value)


def test_the_voice_bitrate_defaults_to_16_kbps(monkeypatch: pytest.MonkeyPatch) -> None:
    with_livekit(monkeypatch)
    monkeypatch.delenv("PTT_AUDIO_BITRATE", raising=False)
    config = AudioConfig.from_env()
    assert config is not None and config.bitrate == 16_000


def test_the_voice_bitrate_can_be_tuned_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with_livekit(monkeypatch)
    monkeypatch.setenv("PTT_AUDIO_BITRATE", "24000")
    config = AudioConfig.from_env()
    assert config is not None and config.bitrate == 24_000


@pytest.mark.parametrize("value", ["abc", "100", "999999", "-24000", ""])
def test_a_silly_bitrate_is_rejected_at_startup(
    monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    with_livekit(monkeypatch)
    monkeypatch.setenv("PTT_AUDIO_BITRATE", value)
    with pytest.raises(ValueError, match="PTT_AUDIO_BITRATE"):
        AudioConfig.from_env()
