"""LiveKit configuration and access tokens (ADR 0011)."""

import jwt
import pytest
from livekit import api

from ptt_call.audio_config import AudioConfig, mint_token
from ptt_call.protocol import Member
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


def test_token_lets_the_user_listen_and_show_the_camera_but_not_speak() -> None:
    claims = api.TokenVerifier("devkey", SECRET).verify(
        mint_token(CFG, Member("room1", "bob"))
    )
    assert claims.identity == "bob" and claims.video is not None
    grants = claims.video
    assert (grants.room_join, grants.room) == (True, "room1")
    assert grants.can_subscribe is True
    assert grants.can_publish is True and grants.can_publish_data is False
    assert grants.can_publish_sources == [
        "camera",
        "screen_share",
    ]  # the floor grants the microphone (ADR 0061, 0069)


def test_token_expires_in_about_an_hour() -> None:
    payload = jwt.decode(
        mint_token(CFG, Member("r", "bob")), SECRET, algorithms=["HS256"]
    )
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


def test_a_token_never_sends_the_voice_agent_into_the_room() -> None:
    """The agent is dispatched only when a moderator calls it (ADR 0057): a token must not do it on creation."""
    with_agent = CFG._replace(agent="Aimee")
    claims = api.TokenVerifier("devkey", SECRET).verify(
        mint_token(with_agent, Member("r", "bob"))
    )
    assert claims.room_config is None or not claims.room_config.agents


def test_the_agent_name_comes_from_ptt_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    for name, value in zip(NAMES, CREDENTIALS, strict=True):
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("PTT_AGENT", " Aimee ")
    cfg = AudioConfig.from_env()
    assert cfg is not None and cfg.agent == "Aimee"


def test_the_token_carries_the_role_for_a_voice_agent_to_read() -> None:
    verify = api.TokenVerifier("devkey", SECRET).verify
    assert verify(mint_token(CFG, Member("r", "bob"))).attributes == {
        "role": "participant"
    }
    assert verify(mint_token(CFG, Member("r", "ana"), "main")).attributes == {
        "role": "main"
    }
