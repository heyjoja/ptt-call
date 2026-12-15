"""Where the recordings are saved: S3 settings from the environment, all or nothing (ADR 0084)."""

import os
from typing import NamedTuple, Self


class RecordingConfig(NamedTuple):
    endpoint: str  # Bunny's S3 endpoint, e.g. https://de-s3.storage.bunnycdn.com
    region: str
    bucket: str
    access_key: str
    secret: str
    prefix: str = "record"  # the folder under which each meeting gets its own: <prefix>/<meeting code>/

    @classmethod
    def from_env(cls) -> Self | None:
        names = ("ENDPOINT", "REGION", "BUCKET", "ACCESS_KEY", "SECRET")
        values = {
            n.lower(): os.environ.get(f"PTT_RECORD_S3_{n}", "").strip() for n in names
        }
        prefix = os.environ.get("PTT_RECORD_PREFIX", "record").strip().strip("/")
        return (
            cls(**values, prefix=prefix or "record") if all(values.values()) else None
        )
