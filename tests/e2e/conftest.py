"""Real-browser fixtures: own server on a free port, Chrome, two joined clients."""

import os
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Error, Playwright, sync_playwright

from tests.e2e.helpers import Client

ROOT = Path(__file__).resolve().parents[2]
LIMITS = {"PTT_TURN_LIMIT": "60", "PTT_CLAIM_LIMIT": "2", "PTT_BEAT_LIMIT": "3"}


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_ready(url: str) -> None:
    for _ in range(100):
        try:
            urllib.request.urlopen(url, timeout=1).close()
            return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError("server did not start")


@pytest.fixture(scope="session")
def base_url() -> Iterator[str]:
    port = _free_port()
    env = {**os.environ, **LIMITS, "PYTHONPATH": str(ROOT / "src")}
    cmd = [sys.executable, "-m", "uvicorn", "ptt_call.server:app", "--port", str(port)]
    proc = subprocess.Popen([*cmd, "--log-level", "warning"], cwd=ROOT, env=env)
    url = f"http://127.0.0.1:{port}"
    try:
        _wait_ready(url)
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)


@pytest.fixture(scope="session")
def pw() -> Iterator[Playwright]:
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def browser(pw: Playwright) -> Iterator[Browser]:
    try:
        chrome = pw.chromium.launch(channel="chrome")
    except Error as err:  # Chrome not installed
        pytest.skip(f"Google Chrome not available: {err}")
    yield chrome
    chrome.close()


@pytest.fixture
def duo(
    browser: Browser, pw: Playwright, base_url: str
) -> Iterator[tuple[Client, Client]]:
    ana = Client(browser.new_context(viewport={"width": 900, "height": 700}), "ana")
    bob = Client(browser.new_context(**pw.devices["iPhone 13"]), "bob")
    code = ana.join(base_url)  # ana creates the meeting and is its main moderator
    bob.join(base_url, code)
    ana.until(lambda v: v["count"] == "2")
    yield ana, bob
    errors = ana.errors + bob.errors
    ana.context.close()
    bob.context.close()
    assert errors == [], "JS errors in the browser"


@pytest.fixture
def trio(
    duo: tuple[Client, Client], browser: Browser, base_url: str
) -> Iterator[tuple[Client, Client, Client]]:
    """ana (main moderator), bob and cy (participants) in the same meeting."""
    ana, bob = duo
    cy = Client(browser.new_context(viewport={"width": 900, "height": 700}), "cy")
    cy.join(base_url, ana.code)
    ana.until(lambda v: v["count"] == "3")
    yield ana, bob, cy
    errors = cy.errors
    cy.context.close()
    assert errors == [], "JS errors in the browser (cy)"
