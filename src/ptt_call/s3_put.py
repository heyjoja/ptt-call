"""Putting one object into the S3 storage (ADR 0086): a signed PUT with the standard library, no client package.

Bunny's S3 API takes a plain AWS Signature V4 request with the bucket in the path.
"""

import asyncio
import hashlib
import hmac
import urllib.request
from datetime import UTC, datetime
from typing import NamedTuple
from urllib.parse import quote, urlsplit

from ptt_call.recording_config import RecordingConfig

TIMEOUT = 30.0  # seconds one upload may take


class Upload(NamedTuple):
    key: str  # the path inside the bucket, e.g. <meeting code>/notes.pdf
    body: bytes
    kind: str  # content type


def _hmac(key: bytes, text: str) -> bytes:
    return hmac.new(key, text.encode(), hashlib.sha256).digest()


def _signature(cfg: RecordingConfig, request: str, stamp: str) -> str:
    day = stamp[:8]
    scope = f"{day}/{cfg.region}/s3/aws4_request"
    text = f"AWS4-HMAC-SHA256\n{stamp}\n{scope}\n{hashlib.sha256(request.encode()).hexdigest()}"
    key = _hmac(
        _hmac(_hmac(_hmac(f"AWS4{cfg.secret}".encode(), day), cfg.region), "s3"),
        "aws4_request",
    )
    return hmac.new(key, text.encode(), hashlib.sha256).hexdigest()


def _request(cfg: RecordingConfig, upload: Upload) -> urllib.request.Request:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    host, path = urlsplit(cfg.endpoint).netloc, f"/{cfg.bucket}/{quote(upload.key)}"
    digest = hashlib.sha256(upload.body).hexdigest()
    signed = "host;x-amz-content-sha256;x-amz-date"
    canonical = f"PUT\n{path}\n\nhost:{host}\nx-amz-content-sha256:{digest}\nx-amz-date:{stamp}\n\n{signed}\n{digest}"
    scope = f"{stamp[:8]}/{cfg.region}/s3/aws4_request"
    auth = f"AWS4-HMAC-SHA256 Credential={cfg.access_key}/{scope}, SignedHeaders={signed}, Signature={_signature(cfg, canonical, stamp)}"
    headers = {
        "x-amz-date": stamp,
        "x-amz-content-sha256": digest,
        "Authorization": auth,
        "Content-Type": upload.kind,
    }
    return urllib.request.Request(
        f"{cfg.endpoint}{path}", upload.body, headers, method="PUT"
    )


def _send(cfg: RecordingConfig, upload: Upload) -> None:
    with urllib.request.urlopen(_request(cfg, upload), timeout=TIMEOUT):
        return


async def put_object(cfg: RecordingConfig, upload: Upload) -> None:
    """Raises when the storage refuses or cannot be reached."""
    await asyncio.to_thread(_send, cfg, upload)
