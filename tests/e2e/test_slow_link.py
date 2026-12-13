"""E2E: a slow link is not mistaken for a dead one, and the page says how good the link is (ADR 0031).

A proxy delays every packet; one-way 1.7 s is a 3.4 s round trip, longer than the old fixed 3 s deadline.
"""

import time
from collections.abc import Iterator

import pytest
from playwright.sync_api import Browser

from tests.e2e.delay_proxy import DelayProxy
from tests.e2e.helpers import Client
from tests.e2e.net_helpers import meeting_sockets

pytestmark = pytest.mark.e2e
WAKE = "document.dispatchEvent(new Event('visibilitychange'))"
Pair = tuple[Client, Client, DelayProxy]  # ana is direct, bob is behind the proxy


@pytest.fixture
def pair(browser: Browser, base_url: str) -> Iterator[Pair]:
    proxy = DelayProxy(int(base_url.rsplit(":", 1)[1]))
    ana = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "ana")
    bob = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "bob")
    bob.page.set_default_timeout(60000)
    code = ana.join(base_url)
    bob.join(proxy.url, code)
    ana.until(lambda v: v["count"] == "2")
    yield ana, bob, proxy
    ana.context.close()
    bob.context.close()
    proxy.stop()


def test_a_link_that_suddenly_becomes_very_slow_does_not_keep_dropping(
    pair: Pair,
) -> None:
    ana, bob, proxy = pair
    before = meeting_sockets(bob.page)
    proxy.delay = 1.7  # a 3.4 s round trip: the old 3 s deadline declared this healthy link dead again and again
    time.sleep(35)
    assert (
        meeting_sockets(bob.page) - before <= 1
    )  # at most the one drop while it learns how slow the link is
    bob.press()
    assert ana.until(lambda v: v["holder"] == "bob", timeout=20)["holder"] == "bob"
    time.sleep(8)
    assert ana.view()["holder"] == "bob"  # a steady slow link does not lose the floor


def test_a_link_that_was_slow_from_the_start_never_drops_at_all(
    browser: Browser, base_url: str
) -> None:
    proxy = DelayProxy(int(base_url.rsplit(":", 1)[1]))
    proxy.delay = 1.7
    ana = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "ana")
    bob = Client(browser.new_context(viewport={"width": 1100, "height": 700}), "bob")
    bob.page.set_default_timeout(120000)
    try:
        code = ana.join(base_url)
        bob.join(proxy.url, code)
        before = meeting_sockets(bob.page)
        time.sleep(30)
        assert meeting_sockets(bob.page) == before
    finally:
        ana.context.close()
        bob.context.close()
        proxy.stop()


def test_the_page_says_how_good_the_link_is(pair: Pair) -> None:
    _, bob, proxy = pair
    bob.page.wait_for_selector('#link-quality[data-level="good"]')
    proxy.delay = 0.9  # a 1.8 s round trip
    bob.page.evaluate(WAKE)  # unlocking a phone checks the link at once
    bob.page.wait_for_selector('#link-quality[data-level="weak"]', timeout=20000)
    assert bob.page.inner_text("#link-quality").startswith("Weak link")
    assert "others may hear you late" in bob.page.get_attribute(
        "#link-quality", "title"
    )  # type: ignore[operator]


def test_a_press_that_is_still_travelling_says_so(pair: Pair) -> None:
    _, bob, proxy = pair
    proxy.delay = 1.0
    bob.press()
    assert bob.until(lambda v: v["ptt"] == "Waiting…", timeout=4)["ptt"] == "Waiting…"
    assert (
        bob.until(lambda v: v["holder"] == "you", timeout=10)["holder"] == "you"
    )  # and then it is granted
