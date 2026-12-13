"""E2E: entering a meeting loads the radio sound behind animation/loading.html, which always finishes a turn (ADR 0036).

The animation turns every 3.6 s (108 frames at 30 per second). The shared test server has it switched off to keep the
suite fast, so these tests run their own server with it on.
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
TURN = 3.5  # seconds: a little under one full turn of the animation
SOUND = "**/static/sound/radio.*"
ANIMATION = "**/animation/loading.html"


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


def test_entering_shows_the_animation_and_it_always_finishes_a_full_turn(
    browser: Browser, animated: Restartable
) -> None:
    context, page, urls = person(browser)
    start = enter(page, animated.url)
    page.wait_for_selector("#entering", state="visible", timeout=3000)
    assert "/animation/loading.html" in page.get_attribute("#entering-frame", "src")  # type: ignore[operator]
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
    assert sum("animation/loading.html" in u for u in urls) == 1
    context.close()


def test_neither_the_animation_nor_the_radio_sound_are_downloaded_before_somebody_enters(
    browser: Browser, animated: Restartable
) -> None:
    context, page, urls = person(browser)
    page.goto(animated.url)
    page.wait_for_selector("#create-open", state="visible")
    page.wait_for_timeout(1500)
    assert not any("animation/loading.html" in u or "/sound/radio" in u for u in urls)
    page.fill("#user", "ana")
    page.click("#create-open")
    page.click("#create")
    page.wait_for_selector("#entering", state="visible", timeout=3000)
    overlay_gone(page)
    assert any("animation/loading.html" in u for u in urls) and any(
        "/sound/radio" in u for u in urls
    )
    context.close()


def test_the_screen_waits_for_the_radio_sound(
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
    )  # more than a whole turn, and before the six seconds after which the page stops waiting
    assert not page.evaluate(
        "document.getElementById('entering').hidden"
    )  # still waiting for the sound
    assert held, "the page asked for the sound"
    held[0].continue_()
    overlay_gone(page, timeout=8)  # and it goes at the end of the turn in progress
    assert page.evaluate("document.body.dataset.view") == "live"
    context.close()


def test_if_the_animation_cannot_be_loaded_the_person_still_gets_in(
    browser: Browser, animated: Restartable
) -> None:
    context, page, _ = person(browser)
    page.route(ANIMATION, lambda route: route.abort())
    start = enter(page, animated.url)
    page.wait_for_selector(
        "#entering", state="visible", timeout=3000
    )  # it appears when the meeting is created
    overlay_gone(page, timeout=10)
    elapsed = time.time() - start
    assert elapsed < 7  # given up after 4 s, nowhere near the 15 s limit
    assert page.evaluate("document.body.dataset.view") == "live"
    context.close()


def test_a_refused_entry_does_not_keep_the_person_behind_the_animation(
    browser: Browser, animated: Restartable
) -> None:
    context, page, _ = person(browser)
    page.goto(animated.url)
    page.fill("#user", "ana")
    page.fill("#room", "nonexistent")
    page.click("#join button")
    page.wait_for_selector(
        "#notice[open]", timeout=4000
    )  # well before a turn of the animation is over
    assert page.evaluate("document.getElementById('entering').hidden")
    context.close()


def test_a_person_who_prefers_less_motion_is_not_shown_the_animation(
    browser: Browser, animated: Restartable
) -> None:
    context, page, urls = person(browser, reduced_motion="reduce")
    start = enter(page, animated.url)
    page.wait_for_function("document.body.dataset.view === 'live'")
    overlay_gone(page, timeout=5)
    assert time.time() - start < TURN and not any(
        "animation/loading.html" in u for u in urls
    )
    context.close()


def test_lite_mode_saves_the_download_of_the_animation(
    browser: Browser, animated: Restartable
) -> None:
    context, page, urls = person(browser)
    start = enter(page, f"{animated.url}/?lite=1")
    page.wait_for_function(
        "document.body.dataset.view === 'live'"
    )  # inside, so the requests that matter have been made
    overlay_gone(page, timeout=5)
    assert time.time() - start < TURN and not any(
        "animation/loading.html" in u for u in urls
    )
    context.close()


def test_with_the_animation_switched_off_the_sound_is_still_loaded_on_entering(
    browser: Browser, base_url: str
) -> None:
    context, page, urls = person(browser)
    page.goto(base_url)
    page.wait_for_selector("#create-open", state="visible")
    assert not any("/sound/radio" in u for u in urls)
    page.fill("#user", "ana")
    page.click("#create-open")
    page.click("#create")
    page.wait_for_function("document.body.dataset.view === 'live'")
    page.wait_for_function("document.getElementById('entering').hidden")
    assert any("/sound/radio" in u for u in urls) and not any(
        "animation/loading.html" in u for u in urls
    )
    context.close()


def test_the_offline_worker_does_not_swallow_the_animation(
    browser: Browser, animated: Restartable
) -> None:
    """The worker answers page loads with the saved page; the animation is loaded into a frame and must be left alone."""
    context, page, _ = person(browser)
    page.goto(animated.url)
    page.wait_for_selector("#create-open", state="visible")
    page.wait_for_function(
        "navigator.serviceWorker && navigator.serviceWorker.controller", timeout=10000
    )
    page.fill("#user", "ana")
    page.click("#create-open")
    start = time.time()
    page.click("#create")
    page.wait_for_selector("#entering", state="visible", timeout=3000)
    page.wait_for_function(
        "document.getElementById('entering-frame').contentWindow.anim !== undefined",
        timeout=5000,
    )
    overlay_gone(page)
    assert time.time() - start >= TURN
    context.close()


def test_the_entering_screen_has_the_colour_of_the_app_background(
    browser: Browser, animated: Restartable
) -> None:
    context, page, _ = person(browser)
    page.goto(animated.url)
    panel = page.evaluate(
        "getComputedStyle(document.querySelector('.panel')).backgroundColor"
    )
    page.fill("#user", "ana")
    page.click("#create-open")
    page.click("#create")
    page.wait_for_selector("#entering", state="visible", timeout=3000)
    look = page.evaluate(
        "[getComputedStyle(document.getElementById('entering')).backgroundColor, getComputedStyle(document.getElementById('entering-frame')).mixBlendMode]"
    )
    assert look == [panel, "multiply"]  # the animation's own white melts into it
    context.close()
