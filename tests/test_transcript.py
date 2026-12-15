"""The recorded audio of a call becomes <code>/transcript.md, one file per person put in time order (ADR 0089)."""

import asyncio
from datetime import UTC, datetime

import pytest

from ptt_call.openai_stt import Heard, SttConfig, _multipart
from ptt_call.recording_config import RecordingConfig
from ptt_call.s3_put import Upload
from ptt_call.transcribe_call import transcribe_call
from ptt_call.transcript import Said, as_json, markdown, merge, parse_name

CFG = RecordingConfig("https://s3.example.com", "de", "zone", "zone", "secret")
T0 = datetime(2026, 12, 15, 5, 5, 47, tzinfo=UTC)


def test_a_recording_name_says_when_it_started_and_whose_it_is() -> None:
    got = parse_name("abc/record/2026-12-15T050547-Ana María.ogg")
    assert got == (T0, "Ana María")
    assert parse_name("abc/record/EG_123.json") is None


def test_turns_come_in_time_order_and_a_persons_close_turns_are_one_line() -> None:
    said = [
        Said("Beto", T0.replace(second=59), "Ahí va"),
        Said("Ana", T0, "Buenas"),
        Said("Ana", T0.replace(second=50), "tardes"),
        Said("Ana", T0.replace(minute=9), "Otra vez"),
    ]
    merged = merge(said)
    assert [(s.person, s.text) for s in merged] == [
        ("Ana", "Buenas tardes"),
        ("Beto", "Ahí va"),
        ("Ana", "Otra vez"),
    ]


def test_the_markdown_and_the_json_carry_every_line() -> None:
    said = [Said("Ana", T0, "Hola", "es")]
    text = markdown(["# Transcripción — Daily"], said)
    assert text.startswith("# Transcripción — Daily\n") and "] Ana: Hola" in text
    assert '"person": "Ana"' in as_json(said) and '"language": "es"' in as_json(said)


def test_the_service_gets_the_model_and_the_file_in_one_upload() -> None:
    body, kind = _multipart(SttConfig("k", "m"), "a.ogg", b"AUDIO")
    assert kind.startswith("multipart/form-data; boundary=")
    assert (
        b'name="model"\r\n\r\nm' in body
        and b'filename="a.ogg"' in body
        and b"AUDIO" in body
    )


def test_without_a_key_transcription_is_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "")
    assert SttConfig.from_env() is None
    monkeypatch.setenv("OPENAI_API_KEY", "sk")
    monkeypatch.setenv("PTT_TRANSCRIBE_MODEL", "")
    cfg = SttConfig.from_env()
    assert cfg is not None and cfg.model == "gpt-transcribe"


def test_a_call_is_transcribed_from_its_audio_and_a_bad_file_does_not_lose_the_rest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    saved: dict[str, bytes] = {}
    keys = [
        "c/record/2026-12-15T050547-Ana.ogg",
        "c/record/2026-12-15T050556-Beto.ogg",
        "c/record/2026-12-15T050600-Eva.ogg",
        "c/record/EG_1.json",
    ]

    async def fake_list(cfg: RecordingConfig, prefix: str) -> list[str]:
        return keys

    async def fake_get(cfg: RecordingConfig, key: str) -> bytes:
        return b"x" * 2000

    async def fake_stt(cfg: SttConfig, name: str, audio: bytes) -> Heard:
        if "Eva" in name:
            raise OSError("refused")
        return Heard(f"hola de {name[20:23]}", "es", 3.0)

    async def fake_put(cfg: RecordingConfig, upload: Upload) -> None:
        saved[upload.key] = upload.body

    for name, fake in (
        ("list_keys", fake_list),
        ("get_object", fake_get),
        ("transcribe", fake_stt),
        ("put_object", fake_put),
    ):
        monkeypatch.setattr(f"ptt_call.transcribe_call.{name}", fake)
    count = asyncio.run(transcribe_call("c", CFG, SttConfig("k"), ["# Head"]))
    assert count == 2 and set(saved) == {"c/transcript.md", "c/transcript.json"}
    text = saved["c/transcript.md"].decode()
    assert (
        text.startswith("# Head")
        and "Ana:" in text
        and "Beto:" in text
        and "Eva" not in text
    )


def test_a_call_with_no_audio_writes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    async def none(cfg: RecordingConfig, prefix: str) -> list[str]:
        return []

    monkeypatch.setattr("ptt_call.transcribe_call.list_keys", none)
    assert asyncio.run(transcribe_call("c", CFG, SttConfig("k"))) == 0
