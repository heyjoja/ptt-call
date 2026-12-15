"""Speech to text with OpenAI (ADR 0088): one audio file in, its text out. Standard library only, like the S3 calls."""

import asyncio
import json
import os
import urllib.request
import uuid
from typing import NamedTuple, Self

URL = "https://api.openai.com/v1/audio/transcriptions"
TIMEOUT = 120.0  # seconds one file may take


class SttConfig(NamedTuple):
    key: str
    model: str = "gpt-transcribe"

    @classmethod
    def from_env(cls) -> Self | None:
        """None (transcription off) when there is no key."""
        key = os.environ.get("OPENAI_API_KEY", "").strip()
        model = os.environ.get("PTT_TRANSCRIBE_MODEL", "").strip() or "gpt-transcribe"
        return cls(key, model) if key else None


class Heard(NamedTuple):
    text: str
    language: str  # the service's own guess, e.g. "es"
    seconds: float  # audio length the service billed


def _multipart(cfg: SttConfig, name: str, audio: bytes) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    head = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="model"\r\n\r\n{cfg.model}\r\n'
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
        "Content-Type: audio/ogg\r\n\r\n"
    ).encode()
    return (
        head + audio + f"\r\n--{boundary}--\r\n".encode(),
        f"multipart/form-data; boundary={boundary}",
    )


def _send(cfg: SttConfig, name: str, audio: bytes) -> Heard:
    body, kind = _multipart(cfg, name, audio)
    headers = {"Authorization": f"Bearer {cfg.key}", "Content-Type": kind}
    with urllib.request.urlopen(
        urllib.request.Request(URL, body, headers), timeout=TIMEOUT
    ) as response:
        data = json.load(response)
    languages = data.get("languages") or [{}]
    return Heard(
        str(data.get("text", "")).strip(),
        str(languages[0].get("code", "")),
        float(data.get("usage", {}).get("seconds", 0)),
    )


async def transcribe(cfg: SttConfig, name: str, audio: bytes) -> Heard:
    """Raises when the service refuses or cannot be reached."""
    return await asyncio.to_thread(_send, cfg, name, audio)
