"""What the page is made of, for the service worker and for the slow-link preload (ADR 0031)."""

import gzip
import hashlib
import json
from functools import lru_cache
from pathlib import Path

STATIC = Path(__file__).parent / "static"
WORKER = Path(__file__).parent / "sw_template.js"


def modules() -> list[str]:
    return [f"/static/{p.name}" for p in sorted(STATIC.glob("*.js"))]


def version() -> str:
    """Changes whenever any file does, so the service worker replaces its saved copy."""
    digest = hashlib.sha1(usedforsecurity=False)
    for path in sorted(p for p in STATIC.rglob("*") if p.is_file()):
        stat = path.stat()
        digest.update(
            f"{path.relative_to(STATIC)}:{stat.st_size}:{stat.st_mtime_ns}".encode()
        )
    return digest.hexdigest()[:12]


@lru_cache(maxsize=32)
def packed_size(path: Path, modified: int) -> int:
    """Bytes on the wire once compressed, the way the server sends text (images and sounds are already compressed)."""
    data = path.read_bytes()
    return (
        len(gzip.compress(data, 9))
        if path.suffix in {".js", ".css", ".html"}
        else len(data)
    )


def call_files() -> dict[str, list[dict[str, object]]]:
    """What a call needs besides the page: the audio library and the join sound, with their sizes (ADR 0031)."""
    paths = [
        STATIC / "vendor" / "livekit-client.umd.js",
        *sorted((STATIC / "sound").glob("radio.*")),
    ]
    return {
        "files": [
            {
                "url": f"/static/{p.relative_to(STATIC).as_posix()}",
                "bytes": p.stat().st_size,
                "packed": packed_size(p, p.stat().st_mtime_ns),
            }
            for p in paths
        ]
    }


def render_worker() -> str:
    shell = [
        "/",
        *(f"/static/{p.name}" for p in sorted(STATIC.glob("*.css"))),
        *modules(),
    ]
    return (
        WORKER.read_text()
        .replace("__VERSION__", version())
        .replace("__SHELL__", json.dumps(shell))
    )
