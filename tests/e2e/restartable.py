"""A server process a test can stop and start again, with its own data folder and settings."""

import os
import subprocess
import sys

from tests.e2e.conftest import LIMITS, ROOT
from tests.e2e.net import free_port, wait_ready


class Restartable:
    def __init__(self, data: str, enabled: bool = True) -> None:
        self.port = free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        self.env = {**os.environ, **LIMITS, "PYTHONPATH": str(ROOT / "src")}
        self.env["PTT_DATA_DIR"] = data if enabled else ""
        self.proc: subprocess.Popen[bytes] | None = None

    def start(self) -> None:
        cmd = [
            sys.executable,
            "-m",
            "uvicorn",
            "ptt_call.server:app",
            "--port",
            str(self.port),
            "--log-level",
            "warning",
        ]
        self.proc = subprocess.Popen(cmd, cwd=ROOT, env=self.env)
        wait_ready(self.url)

    def stop(self) -> None:
        if self.proc:
            self.proc.terminate()
            self.proc.wait(timeout=10)
            self.proc = None
