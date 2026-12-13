"""E2E: a phone used as a walkie-talkie keeps its screen on, can hear on iOS and says when a press is lost (ADR 0026)."""

from collections.abc import Iterator

import pytest
from playwright.sync_api import Browser, Playwright

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
STUBS = """
window.__wake = []; window.__buzz = []; window.__sent = [];
Object.defineProperty(navigator, 'wakeLock', { configurable: true, value: { request: async (type) => {
  const lock = { type, released: false, release: async () => { lock.released = true; }, addEventListener() {} };
  window.__wake.push(lock); return lock; } } });
navigator.vibrate = (pattern) => { window.__buzz.push(pattern); return true; };
const realSend = WebSocket.prototype.send;
WebSocket.prototype.send = function (d) { window.__sent.push(String(d)); return realSend.call(this, d); };
"""
WAKE = "document.dispatchEvent(new Event('visibilitychange'))"
CUT_LINK = """() => { const s = window.__sockets.filter((x) => x.url.includes('/ws/')).at(-1);
  Object.defineProperty(s, 'readyState', { value: 3 }); }"""  # the page still thinks it is connected


@pytest.fixture
def solo(browser: Browser, pw: Playwright, base_url: str) -> Iterator[Client]:
    cy = Client(browser.new_context(**pw.devices["iPhone 13"]), "cy")
    cy.page.add_init_script(STUBS)
    cy.join(base_url)
    yield cy
    cy.context.close()


def test_the_screen_is_kept_on_while_in_a_meeting(solo: Client) -> None:
    assert solo.page.evaluate("window.__wake.map((l) => l.type)") == ["screen"]


def test_the_screen_lock_comes_back_after_the_system_released_it(solo: Client) -> None:
    solo.page.evaluate(
        "window.__wake[0].released = true"
    )  # what a phone does when the page was hidden
    solo.page.evaluate(WAKE)
    solo.page.wait_for_function("window.__wake.length === 2")


def test_a_press_that_cannot_be_sent_says_so_and_buzzes(solo: Client) -> None:
    solo.page.evaluate(CUT_LINK)
    solo.press()
    view = solo.until(lambda v: "not connected" in v["status"].lower())
    assert "not connected" in view["status"].lower()
    assert solo.page.evaluate("window.__buzz.length") >= 1
    assert "talking" not in view["pttClass"]


def test_a_press_also_checks_the_link_is_alive(solo: Client) -> None:
    solo.page.evaluate("window.__sent.length = 0")
    solo.press()
    solo.until(lambda v: v["holder"] == "cy")
    assert any('"ping"' in m for m in solo.page.evaluate("window.__sent"))


@pytest.mark.usefixtures("needs_livekit")
def test_blocked_sound_offers_a_button_that_unlocks_it(solo: Client) -> None:
    solo.until(lambda v: v["audio"].startswith("Audio: connected"), timeout=15)
    solo.page.evaluate(
        "window.__starts = 0; const r = window.pttAudio.room(); const s = r.startAudio.bind(r);"
        "r.startAudio = () => { window.__starts++; return s(); };"
        "r.emit('audioPlaybackChanged', false)"  # what iOS does when playback is blocked
    )
    solo.page.click("#enable-sound")
    solo.page.wait_for_function("window.__starts >= 1")
    solo.page.wait_for_selector("#enable-sound", state="hidden")
