"""E2E: the radio sound plays when I enter and when someone else enters (ADR 0022)."""

import pytest
from playwright.sync_api import Browser

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
COUNT_PLAYS = "window.plays = 0; HTMLMediaElement.prototype.play = function () { window.plays++; return Promise.resolve(); };"


def test_the_sound_plays_for_my_entry_and_for_each_newcomer(
    guest: Client, browser: Browser, base_url: str
) -> None:
    guest.page.add_init_script(COUNT_PLAYS)
    code = guest.page.request.post(f"{base_url}/meetings").json()["code"]
    guest.join(base_url, code)
    guest.page.wait_for_function("window.plays === 1")  # my own entry
    newcomer = Client(browser.new_context(), "dee")
    newcomer.join(base_url, code)
    guest.page.wait_for_function("window.plays === 2")  # someone else came in
    newcomer.context.close()
