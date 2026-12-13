"""E2E: what a slow connection downloads, and what it can do offline (ADR 0031)."""

import pytest
from playwright.sync_api import Browser, BrowserContext, Page

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
LITE_BUDGET_KB = 60  # gzipped bytes on the wire before a meeting is joined, without fonts and without the audio library
FULL_BUDGET_KB = 100  # the same with the four Poppins weights


def load(context: BrowserContext, url: str) -> tuple[Page, list[str], list[int]]:
    page = context.new_page()
    urls: list[str] = []
    sizes: list[int] = []
    cdp = context.new_cdp_session(page)
    cdp.send("Network.enable")
    cdp.on(
        "Network.loadingFinished", lambda e: sizes.append(int(e["encodedDataLength"]))
    )
    page.on("request", lambda r: urls.append(r.url))
    page.goto(url, wait_until="load")
    page.wait_for_selector("#create-open", state="visible")
    return page, urls, sizes


def test_the_first_visit_downloads_a_fraction_of_what_it_did(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context()
    _, urls, sizes = load(context, base_url)
    assert not any(
        "livekit-client" in u for u in urls
    )  # the audio library waits until a meeting needs it
    assert sum(sizes) / 1024 <= FULL_BUDGET_KB, f"{sum(sizes) / 1024:.0f} KB"
    context.close()


def test_lite_mode_skips_the_fonts_and_stays_under_the_small_budget(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context()
    page, urls, sizes = load(context, f"{base_url}/?lite=1")
    assert page.evaluate("document.documentElement.dataset.lite") == "1"
    assert not any(u.endswith(".woff2") for u in urls)
    assert sum(sizes) / 1024 <= LITE_BUDGET_KB, f"{sum(sizes) / 1024:.0f} KB"
    context.close()


def test_the_normal_page_uses_the_brand_font(browser: Browser, base_url: str) -> None:
    context = browser.new_context()
    page, urls, _ = load(context, base_url)
    assert page.evaluate("document.documentElement.dataset.lite") is None
    assert any(u.endswith(".woff2") for u in urls)
    context.close()


def test_a_saved_data_preference_turns_lite_mode_on_by_itself(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context()
    context.add_init_script(
        "Object.defineProperty(navigator, 'connection', { value: { saveData: true } })"
    )
    page, urls, _ = load(context, base_url)
    assert page.evaluate("document.documentElement.dataset.lite") == "1"
    assert not any(u.endswith(".woff2") for u in urls)
    context.close()


def test_the_audio_library_is_only_downloaded_when_a_meeting_has_audio(
    browser: Browser, base_url: str, livekit_env: dict[str, str] | None
) -> None:
    context = browser.new_context()
    urls: list[str] = []
    context.on("request", lambda r: urls.append(r.url))
    ana = Client(context, "ana")
    ana.join(base_url)
    ana.page.wait_for_timeout(1500)
    assert any("livekit-client" in u for u in urls) == (livekit_env is not None)
    context.close()


def test_the_page_opens_again_offline_from_the_service_worker(
    browser: Browser, base_url: str
) -> None:
    context = browser.new_context()
    page, _, _ = load(context, base_url)
    page.wait_for_function(
        "navigator.serviceWorker && navigator.serviceWorker.controller"
    )
    context.set_offline(True)
    page.reload()
    assert page.is_visible("#create-open")  # no network at all, and the page is there
    assert (
        page.evaluate("typeof navigator.serviceWorker.controller.scriptURL") == "string"
    )
    context.close()
