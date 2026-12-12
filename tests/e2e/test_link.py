"""E2E: the meeting code lives in the address bar, so the link can be shared (ADR 0013)."""

import pytest

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]


def test_creating_a_meeting_puts_its_code_in_the_address_bar(duo: Duo) -> None:
    ana, _ = duo
    assert ana.page.url.endswith(f"/m/{ana.code}")


def test_joining_by_typing_a_code_also_updates_the_address(duo: Duo) -> None:
    _, bob = duo
    bob.until(lambda v: v["count"] == "2")
    assert bob.page.url.endswith(f"/m/{bob.code}")


def test_opening_the_shared_link_prefills_the_meeting(
    duo: Duo, guest: Client, base_url: str
) -> None:
    ana, _ = duo
    guest.page.goto(f"{base_url}/m/{ana.code}")
    assert guest.page.input_value("#room") == ana.code
    guest.page.fill("#user", "cy")
    guest.page.click("#join button")
    assert ana.until(lambda v: v["count"] == "3")["count"] == "3"


def test_a_link_to_an_unknown_meeting_says_so(guest: Client, base_url: str) -> None:
    guest.page.goto(f"{base_url}/m/nonexistent")
    guest.page.fill("#user", "cy")
    guest.page.click("#join button")
    assert "not found" in guest.until(lambda v: "not found" in v["status"])["status"]
    assert guest.page.url.endswith("/m/nonexistent")  # the link stays as it was opened
