"""Listing and reading what is in the S3 storage (ADR 0089)."""

import re
from urllib.parse import quote

from ptt_call.recording_config import RecordingConfig
from ptt_call.s3_http import S3Call, request

MAX_KEYS = 1000  # one answer of the list call; a meeting has far fewer files


async def list_keys(cfg: RecordingConfig, prefix: str) -> list[str]:
    query = f"list-type=2&max-keys={MAX_KEYS}&prefix={quote(prefix, safe='')}"
    xml = (await request(cfg, S3Call("GET", query=query))).decode()
    return re.findall(r"<Key>(.*?)</Key>", xml)


async def get_object(cfg: RecordingConfig, key: str) -> bytes:
    return await request(cfg, S3Call("GET", key))
