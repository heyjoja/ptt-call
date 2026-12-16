"""E2E: entering a meeting shows an announce pill with a phrase for 4 seconds while the sound loads (ADR 0036, 0126).

The shared test server has the screen switched off to keep the suite fast, so these tests run their own server with it on.
"""

import shutil
import tempfile
import time
from collections.abc import Iterator
from typing import Any

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, Route

from tests.e2e.restartable import Restartable

pytestmark = pytest.mark.e2e
TURN = 3.9  # seconds: a little under the 4 the screen always stays
SOUND = "**/static/sound/aura.*"


@pytest.fixture
def animated() -> Iterator[Restartable]:
    data = tempfile.mkdtemp(prefix="ptt-entering-")
    server = Restartable(data)
    server.env["PTT_LOADING_ANIMATION"] = "1"
    server.start()
    yield server
    server.stop()
    shutil.rmtree(data, ignore_errors=True)


def person(browser: Browser, **options: Any) -> tuple[BrowserContext, Page, list[str]]:
    context = browser.new_context(viewport={"width": 1100, "height": 700}, **options)
    page = context.new_page()
    urls: list[str] = []
    context.on(
        "request", lambda r: urls.append(r.url)
    )  # the context also hears what the offline worker asks for
    return context, page, urls


def enter(page: Page, url: str) -> float:
    """Create a meeting and return when the click happened."""
    page.goto(url)
    page.fill("#user", "ana")
    page.click("#create-open")
    start = time.time()
    page.click("#create")
    return start


def overlay_gone(page: Page, timeout: float = 15) -> None:
    page.wait_for_function(
        "document.getElementById('entering').hidden", timeout=timeout * 1000
    )


def test_entering_shows_a_phrase_in_the_pill_and_stays_four_seconds(
    browser: Browser, animated: Restartable
) -> None:
    context, page, _ = person(browser)
    start = enter(page, animated.url)
    page.wait_for_selector("#entering", state="visible", timeout=3000)
    first = page.inner_text("#entering-phrase")
    assert first and "{x}" not in first
    page.wait_for_function(
        "document.getElementById('entering-phrase').textContent !== arguments[0]",
        arg=first,
        timeout=3000,
    )  # the phrase changes while it waits
    assert page.evaluate(
        "document.querySelector('.app').inert"
    )  # nothing can be pressed behind it
    overlay_gone(page)
    assert (
        time.time() - start >= TURN
    )  # even though the connection and the sound were ready in a blink
    assert page.evaluate("document.body.dataset.view") == "live" and not page.evaluate(
        "document.querySelector('.app').inert"
    )
    assert page.evaluate("!document.querySelector('iframe')")
    context.close()


def test_the_screen_waits_for_the_aura_sound(
    browser: Browser, animated: Restartable
) -> None:
    context, page, _ = person(browser)
    held: list[Route] = []
    context.route(
        SOUND, lambda route: held.append(route)
    )  # the sound is stuck on the way (the context sees media requests, the page does not)
    enter(page, animated.url)
    page.wait_for_selector("#entering", state="visible", timeout=3000)
    page.wait_for_timeout(
        5000
    )  # longer than the 4 seconds, and well before the 15 after which the page stops waiting
    assert not page.evaluate(
        "document.getElementById('entering').hidden"
    )  # still waiting for the sound
    assert held, "the page asked for the sound"
    held[0].continue_()
    overlay_gone(page, timeout=8)  # and it goes at the end of the turn in progress
    assert page.evaluate("document.body.dataset.view") == "live"
    context.close()


def test_a_refused_entry_does_not_keep_the_person_behind_the_screen(
    browser: Browser, animated: Restartable
) -> None:
    context, page, _ = person(browser)
    page.goto(animated.url)
    page.fill("#user", "ana")
    page.fill("#room", "nonexistent")
    page.click("#join button")
    page.wait_for_selector(
        "#notice[open]", timeout=4000
    )  # well before the 4 seconds are over
    assert page.evaluate("document.getElementById('entering').hidden")
    context.close()


def test_a_person_who_prefers_less_motion_is_not_shown_the_screen(
    browser: Browser, animated: Restartable
) -> None:
    context, page, _ = person(browser, reduced_motion="reduce")
    start = enter(page, animated.url)
    page.wait_for_function("document.body.dataset.view === 'live'")
    overlay_gone(page, timeout=5)
    assert time.time() - start < TURN
    context.close()


def test_lite_mode_does_not_make_anybody_wait(
    browser: Browser, animated: Restartable
) -> None:
    context, page, _ = person(browser)
    start = enter(page, f"{animated.url}/?lite=1")
    page.wait_for_function(
        "document.body.dataset.view === 'live'"
    )  # inside, so the requests that matter have been made
    overlay_gone(page, timeout=5)
    assert time.time() - start < TURN
    context.close()


def test_with_the_screen_switched_off_the_sound_is_still_loaded_on_entering(
    browser: Browser, base_url: str
) -> None:
    context, page, urls = person(browser)
    page.goto(base_url)
    page.wait_for_selector("#create-open", state="visible")
    assert not any("/sound/aura" in u for u in urls)
    page.fill("#user", "ana")
    page.click("#create-open")
    page.click("#create")
    page.wait_for_function("document.body.dataset.view === 'live'")
    page.wait_for_function("document.getElementById('entering').hidden")
    assert any("/sound/aura" in u for u in urls)
    context.close()
