"""Where the recordings go: Bunny's S3 settings from the environment, all or nothing (ADR 0084)."""

import pytest

from ptt_call.recording_config import RecordingConfig

NAMES = ("ENDPOINT", "REGION", "BUCKET", "ACCESS_KEY", "SECRET")


def test_all_five_settings_turn_recording_on(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in NAMES:
        monkeypatch.setenv(f"PTT_RECORD_S3_{name}", name.lower())
    monkeypatch.setenv("PTT_RECORD_PREFIX", "audio")
    cfg = RecordingConfig.from_env()
    assert cfg is not None and cfg.bucket == "bucket" and cfg.prefix == "audio"


@pytest.mark.parametrize("missing", NAMES)
def test_a_missing_setting_leaves_recording_off(
    monkeypatch: pytest.MonkeyPatch, missing: str
) -> None:
    for name in NAMES:
        monkeypatch.setenv(f"PTT_RECORD_S3_{name}", "x")
    monkeypatch.setenv(f"PTT_RECORD_S3_{missing}", "")
    assert RecordingConfig.from_env() is None


def test_the_folder_is_record_unless_said_otherwise(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in NAMES:
        monkeypatch.setenv(f"PTT_RECORD_S3_{name}", "x")
    monkeypatch.delenv("PTT_RECORD_PREFIX", raising=False)
    cfg = RecordingConfig.from_env()
    assert cfg is not None and cfg.prefix == "record"
