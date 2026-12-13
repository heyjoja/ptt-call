"""Real-browser fixtures: own server on a free port, Chrome, two joined clients."""

import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Error, Playwright, sync_playwright

from tests.e2e.helpers import Client
from tests.e2e.livekit_server import livekit
from tests.e2e.net import free_port, wait_ready

ROOT = Path(__file__).resolve().parents[2]
FAKE_MEDIA = [  # a beep instead of a real microphone, no permission prompt
    "--use-fake-device-for-media-stream",
    "--use-fake-ui-for-media-stream",
    "--autoplay-policy=no-user-gesture-required",
]
LIMITS = {
    "PTT_TURN_LIMIT": "60",
    "PTT_CLAIM_LIMIT": "2",
    "PTT_BEAT_LIMIT": "3",
    "PTT_EMPTY_LIMIT": "4",  # an empty meeting is closed after 4 s here (120 s by default)
    "PTT_LOADING_ANIMATION": "0",  # the entering animation lasts 3.6 s: off here, on in its own tests
    "PTT_GRACE_LIMIT": "3",  # a dropped connection keeps its place for 3 s here (15 s by default)
}


@pytest.fixture(scope="session")
def livekit_env() -> Iterator[dict[str, str] | None]:
    with livekit() as env:
        yield env


@pytest.fixture(scope="session")
def base_url(livekit_env: dict[str, str] | None) -> Iterator[str]:
    port, data = free_port(), tempfile.mkdtemp(prefix="ptt-e2e-")
    env = {
        **os.environ,
        **LIMITS,
        **(livekit_env or {}),
        "PYTHONPATH": str(ROOT / "src"),
        "PTT_DATA_DIR": data,
    }
    cmd = [sys.executable, "-m", "uvicorn", "ptt_call.server:app", "--port", str(port)]
    proc = subprocess.Popen([*cmd, "--log-level", "warning"], cwd=ROOT, env=env)
    url = f"http://127.0.0.1:{port}"
    try:
        wait_ready(url)
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)
        shutil.rmtree(data, ignore_errors=True)


@pytest.fixture(scope="session")
def pw() -> Iterator[Playwright]:
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def browser(pw: Playwright) -> Iterator[Browser]:
    try:
        chrome = pw.chromium.launch(channel="chrome", args=FAKE_MEDIA)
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


@pytest.fixture
def guest(browser: Browser) -> Iterator[Client]:
    """A visitor who is not part of the duo/trio (for shared links, unknown meetings...)."""
    client = Client(browser.new_context(), "cy")
    yield client
    errors = client.errors
    client.context.close()
    assert errors == [], "JS errors in the browser (guest)"


@pytest.fixture
def needs_livekit(livekit_env: dict[str, str] | None) -> None:
    if livekit_env is None:
        pytest.skip("livekit-server is not installed")
