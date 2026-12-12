"""E2E: people with real names can join, and a refusal explains itself (ADR 0018)."""

import pytest
from playwright.sync_api import Browser

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e


def joined(browser: Browser, where: tuple[str, str], name: str) -> Client:
    """A visitor called `name` who joins the meeting at `where` = (base url, code)."""
    guest = Client(browser.new_context(), name)
    guest.join(*where)
    return guest


def test_a_name_with_a_space_and_an_accent_joins_and_is_listed(
    duo: tuple[Client, Client], browser: Browser, base_url: str
) -> None:
    ana, _ = duo
    juan = joined(browser, (base_url, ana.code), "Juan Pérez")
    try:
        assert (
            "Juan Pérez" in ana.until(lambda v: "Juan Pérez" in v["members"])["members"]
        )
        assert "you" in " ".join(juan.until(lambda v: v["count"] == "3")["members"])
    finally:
        juan.context.close()


def test_an_invalid_name_says_what_is_wrong(
    duo: tuple[Client, Client], browser: Browser, base_url: str
) -> None:
    ana, _ = duo
    bad = joined(browser, (base_url, ana.code), "<b>")
    try:
        status = bad.until(lambda v: "invalid name" in v["status"], timeout=10)[
            "status"
        ]
        assert "letters" in status  # tells the person what is allowed
    finally:
        bad.context.close()


def test_a_meeting_code_pasted_with_spaces_around_it_still_works(
    duo: tuple[Client, Client], browser: Browser, base_url: str
) -> None:
    ana, _ = duo
    guest = joined(browser, (base_url, f"  {ana.code} "), "Luz")
    try:
        assert ana.until(lambda v: "Luz" in v["members"])["count"] == "3"
    finally:
        guest.context.close()
