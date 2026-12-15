"""Putting one object into the S3 storage (ADR 0086)."""

from typing import NamedTuple

from ptt_call.recording_config import RecordingConfig
from ptt_call.s3_http import S3Call, request


class Upload(NamedTuple):
    key: str  # the path inside the bucket, e.g. <meeting code>/notes.pdf
    body: bytes
    kind: str  # content type


async def put_object(cfg: RecordingConfig, upload: Upload) -> None:
    """Raises when the storage refuses or cannot be reached."""
    await request(cfg, S3Call("PUT", upload.key, body=upload.body, kind=upload.kind))
