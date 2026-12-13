"""E2E: on a very slow link the call tools download first, with a progress bar, and only then can a call start (ADR 0031)."""

import re

import pytest
from playwright.sync_api import Browser, BrowserContext, Page

from tests.e2e.helpers import Client
from tests.e2e.net_helpers import meeting_sockets

pytestmark = pytest.mark.e2e
LIB = "livekit-client"
WATCH = """
window.__bars = []; window.__sawLoading = false;
new MutationObserver(() => {
  const bar = document.getElementById('loading-bar');
  if (document.body && document.body.dataset.loading) window.__sawLoading = true;
  if (bar && document.body.dataset.loading) window.__bars.push(Number(bar.value));
}).observe(document, { subtree: true, attributes: true, childList: true });
"""


def throttle(context: BrowserContext, page: Page, kbit: int, latency_ms: int) -> None:
    cdp = context.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.send(
        "Network.setCacheDisabled", {"cacheDisabled": True}
    )  # the browser shares its cache between tests: measure a real download
    cdp.send(
        "Network.emulateNetworkConditions",
        {
            "offline": False,
            "latency": latency_ms,
            "downloadThroughput": kbit * 1024 / 8,
            "uploadThroughput": kbit * 1024 / 8,
        },
    )


def inert(page: Page) -> bool:
    return bool(page.evaluate("document.querySelector('.mode-choose').inert"))


def test_on_a_slow_link_the_tools_load_first_and_a_bar_shows_it(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context()
    page = context.new_page()
    page.add_init_script(WATCH)
    urls: list[str] = []
    page.on("request", lambda r: urls.append(r.url))
    throttle(context, page, kbit=600, latency_ms=100)
    page.goto(f"{base_url}/?slow=1")
    page.wait_for_selector("#loading", state="visible")
    assert "slow" in page.inner_text("#loading-text").lower()
    assert inert(page)  # nothing to click yet: one thing at a time
    page.wait_for_function(
        "document.getElementById('loading-detail').textContent.includes(' KB of ')"
    )
    sizes = [
        int(n) for n in re.findall(r"(\d+) KB", page.inner_text("#loading-detail"))
    ]
    assert len(sizes) == 2 and 100 <= sizes[1] <= 250, (
        sizes
    )  # what travels (about 160 KB), not the 612 KB it unpacks to
    page.wait_for_selector("#loading", state="hidden", timeout=60000)
    bars = page.evaluate("window.__bars")
    assert any(0 < v < 100 for v in bars), bars  # it moved in steps, not 0 to done
    assert bars == sorted(bars)  # and never backwards
    assert not inert(page)
    assert sum(LIB in u for u in urls) == 1  # fetched once, here, and kept for the call
    context.close()


def test_a_fast_link_never_sees_the_bar(browser: Browser, base_url: str) -> None:
    context = browser.new_context()
    page = context.new_page()
    page.add_init_script(WATCH)
    page.goto(base_url)
    page.wait_for_selector("#create-open", state="visible")
    assert not page.is_visible("#loading") and not inert(page)
    assert page.evaluate("window.__sawLoading") is False
    context.close()


def test_a_link_that_measures_slow_is_noticed_without_being_told(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context()
    page = context.new_page()
    page.add_init_script(WATCH)
    throttle(context, page, kbit=120, latency_ms=700)
    page.goto(base_url, timeout=120000)
    page.wait_for_function("window.__sawLoading === true", timeout=120000)
    page.wait_for_selector("#loading", state="hidden", timeout=120000)
    assert not inert(page)
    context.close()


def test_if_the_tools_cannot_be_downloaded_the_person_is_told_and_can_still_go_on(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context()
    page = context.new_page()
    page.route(f"**/{LIB}*", lambda route: route.abort())
    page.goto(f"{base_url}/?slow=1")
    page.wait_for_selector("#loading-retry", state="visible")
    assert "could not" in page.inner_text("#loading-text").lower()
    assert not inert(page)  # a failed download must not lock the page
    page.unroute(f"**/{LIB}*")
    page.click("#loading-retry")
    page.wait_for_selector("#loading", state="hidden", timeout=30000)
    context.close()


def test_an_automatic_rejoin_waits_until_the_tools_are_in(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context()
    ana = Client(context, "ana")
    code = ana.join(base_url)  # on a good link
    throttle(context, ana.page, kbit=400, latency_ms=100)
    ana.page.goto(
        f"{base_url}/m/{code}?slow=1"
    )  # the saved session would rejoin at once
    ana.page.wait_for_selector("#loading", state="visible")
    assert (
        meeting_sockets(ana.page) == 0
    )  # still downloading: no meeting connection yet
    ana.page.wait_for_selector("#loading", state="hidden", timeout=60000)
    ana.page.wait_for_function("document.body.dataset.view === 'live'", timeout=30000)
    assert meeting_sockets(ana.page) == 1
    context.close()


@pytest.mark.usefixtures("needs_livekit")
def test_the_call_reuses_the_tools_it_already_downloaded(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context()
    ana = Client(context, "ana")
    ana.page.goto(f"{base_url}/?slow=1")
    ana.page.wait_for_selector("#loading", state="hidden", timeout=60000)
    ana.join(
        base_url
    )  # a fresh page load, as when the person comes back to start the call
    ana.until(lambda v: v["audio"].startswith("Audio: connected"), timeout=20)
    sizes = ana.page.evaluate(
        "performance.getEntriesByType('resource').filter((e) => e.name.includes('livekit-client')).map((e) => e.transferSize)"
    )
    assert sizes and all(size == 0 for size in sizes), (
        sizes
    )  # served from the cache: nothing more to download
    context.close()
