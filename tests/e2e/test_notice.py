"""E2E: a meeting that cannot be found is announced in a popup, not only in the status line."""

import pytest

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e


def test_joining_a_missing_meeting_opens_a_popup_that_closes_with_ok(
    guest: Client, base_url: str
) -> None:
    guest.page.goto(base_url)
    guest.page.fill("#user", "cy")
    guest.page.fill("#room", "nonexistent")
    guest.page.click("#join button")
    guest.page.wait_for_selector("#notice[open]", timeout=10_000)
    assert "nonexistent" in guest.page.inner_text(
        "#notice"
    ) and "not found" in guest.page.inner_text("#notice")
    guest.page.click("#notice-ok")
    assert not guest.page.is_visible("#notice")
    assert (
        guest.page.evaluate("document.activeElement.id") == "room"
    )  # ready to fix the code


def test_other_refusals_do_not_open_the_popup(guest: Client, base_url: str) -> None:
    guest.page.goto(base_url)
    guest.page.fill("#user", "bad<name>")
    guest.page.fill("#room", "whatever")
    guest.page.click("#join button")
    guest.until(lambda v: v["status"] != "")
    assert not guest.page.is_visible("#notice")
