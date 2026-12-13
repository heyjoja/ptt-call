"""E2E: at any browser zoom the page fits the window: only inner panels may scroll (ADR 0029).

Zooming 200% in a 1280x800 window is the same as a 640x400 window, so the sizes below stand for zoom levels.
"""

from collections.abc import Iterator

import pytest
from playwright.sync_api import Browser

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
SIZES = [  # (width, height): 100%, 125%, 150%, 200%, 300% of a 1280x800 window, a phone, a short window
    (1280, 800), (1024, 640), (853, 533), (640, 400), (427, 267), (390, 844), (900, 420), (320, 200),
]  # fmt: skip
PAGE_SCROLL = "() => [document.documentElement.scrollHeight - innerHeight, document.documentElement.scrollWidth - innerWidth]"
BOX = "(s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }"


@pytest.fixture(params=SIZES, ids=lambda s: f"{s[0]}x{s[1]}")
def small(request: pytest.FixtureRequest, browser: Browser) -> Iterator[Client]:
    width, height = request.param
    client = Client(
        browser.new_context(viewport={"width": width, "height": height}), "ana"
    )
    yield client
    client.context.close()


def test_the_lobby_fits_the_window(small: Client, base_url: str) -> None:
    small.page.goto(base_url)
    small.page.wait_for_selector("#lobby")
    assert small.page.evaluate(PAGE_SCROLL) == [0, 0]


def test_the_meeting_fits_the_window_and_the_talk_button_stays_reachable(
    small: Client, base_url: str, browser: Browser
) -> None:
    small.join(base_url)
    others = [Client(browser.new_context(), name) for name in ("bob", "cy", "dan")]
    try:
        for other in others:
            other.join(base_url, small.code)
        small.until(lambda v: v["count"] == "4")
        assert small.page.evaluate(PAGE_SCROLL) == [0, 0]
        size = small.page.viewport_size
        assert size is not None
        if size["height"] >= 267:
            left, top, right, bottom = small.page.evaluate(BOX, "#ptt")
            assert 0 <= left and right <= size["width"]
            assert 0 <= top and bottom <= size["height"]
    finally:
        for other in others:
            other.context.close()
