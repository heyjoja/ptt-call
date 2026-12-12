"""A throwaway local LiveKit server for the audio E2E tests (skipped when not installed)."""

import shutil
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager

from tests.e2e.net import free_port, wait_ready

SECRET = "k" * 40
CONFIG = """port: {port}
bind_addresses: ["127.0.0.1"]
rtc:
  tcp_port: {tcp}
  udp_port: {udp}
  node_ip: 127.0.0.1
  use_external_ip: false
keys:
  devkey: {secret}
"""


def _app_env(port: int) -> dict[str, str]:
    return {
        "LIVEKIT_URL": f"ws://127.0.0.1:{port}",
        "LIVEKIT_API_KEY": "devkey",
        "LIVEKIT_API_SECRET": SECRET,
    }


@contextmanager
def livekit() -> Iterator[dict[str, str] | None]:
    """Yields the LIVEKIT_* environment for the app, or None if livekit-server is missing."""
    binary = shutil.which("livekit-server")
    if binary is None:
        yield None
        return
    port = free_port()
    config = CONFIG.format(port=port, tcp=free_port(), udp=free_port(), secret=SECRET)
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    proc = subprocess.Popen([binary, "--config-body", config], **quiet)  # type: ignore[call-overload]
    try:
        wait_ready(f"http://127.0.0.1:{port}")
        yield _app_env(port)
    finally:
        proc.kill()  # SIGTERM starts a graceful drain that waits for rooms to empty
        proc.wait(timeout=10)
