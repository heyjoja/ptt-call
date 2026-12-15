"""Signed requests to the S3 storage with the standard library (ADR 0086, 0089): AWS Signature V4, bucket in the path."""

import asyncio
import hashlib
import hmac
import urllib.request
from datetime import UTC, datetime
from typing import NamedTuple
from urllib.parse import quote, urlsplit

from ptt_call.recording_config import RecordingConfig

TIMEOUT = 60.0  # seconds one request may take


class S3Call(NamedTuple):
    method: str  # GET | PUT
    key: str = ""  # the path inside the bucket
    query: str = ""  # already in canonical form, e.g. list-type=2&prefix=abc%2F
    body: bytes = b""
    kind: str = ""  # content type of the body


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


def signed(cfg: RecordingConfig, call: S3Call) -> urllib.request.Request:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    host, path = urlsplit(cfg.endpoint).netloc, f"/{cfg.bucket}/{quote(call.key)}"
    digest = hashlib.sha256(call.body).hexdigest()
    signed_headers = "host;x-amz-content-sha256;x-amz-date"
    canonical = (
        f"{call.method}\n{path}\n{call.query}\nhost:{host}\nx-amz-content-sha256:{digest}\nx-amz-date:{stamp}\n\n"
        f"{signed_headers}\n{digest}"
    )
    scope = f"{stamp[:8]}/{cfg.region}/s3/aws4_request"
    auth = (
        f"AWS4-HMAC-SHA256 Credential={cfg.access_key}/{scope}, SignedHeaders={signed_headers}, "
        f"Signature={_signature(cfg, canonical, stamp)}"
    )
    headers = {
        "x-amz-date": stamp,
        "x-amz-content-sha256": digest,
        "Authorization": auth,
    }
    if call.kind:
        headers["Content-Type"] = call.kind
    url = f"{cfg.endpoint}{path}" + (f"?{call.query}" if call.query else "")
    return urllib.request.Request(url, call.body or None, headers, method=call.method)


def _send(cfg: RecordingConfig, call: S3Call) -> bytes:
    with urllib.request.urlopen(signed(cfg, call), timeout=TIMEOUT) as response:
        data: bytes = response.read()
        return data


async def request(cfg: RecordingConfig, call: S3Call) -> bytes:
    """The body of the answer. Raises when the storage refuses or cannot be reached."""
    return await asyncio.to_thread(_send, cfg, call)
