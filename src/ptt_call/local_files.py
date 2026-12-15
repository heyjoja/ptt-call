"""Forgetting a meeting's folder in the data directory once its files are safe in the S3 storage (ADR 0087)."""

import shutil
from collections.abc import Container
from pathlib import Path


def forget(data_dir: Path | None, code: str, open_now: Container[str]) -> None:
    """Delete `<data_dir>/<code>` unless the meeting is open again. Only a plain folder name is accepted, so a code can
    never point outside the data folder."""
    if (
        data_dir is None
        or not code
        or Path(code).name != code
        or code in (".", "..")
        or code in open_now
    ):
        return
    shutil.rmtree(data_dir / code, ignore_errors=True)
