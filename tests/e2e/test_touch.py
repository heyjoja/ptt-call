"""E2E: a touch the phone cancels must not leave the talk button stuck holding the floor."""

import pytest

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
Duo = tuple[Client, Client]


def test_a_cancelled_touch_lets_go_of_the_floor(duo: Duo) -> None:
    ana, bob = duo
    ana.page.dispatch_event("#ptt", "pointerdown")
    assert bob.until(lambda v: v["holder"] == "ana")["holder"] == "ana"
    ana.page.dispatch_event(
        "#ptt", "pointercancel"
    )  # the phone took the touch away: no pointerup
    assert bob.until(lambda v: v["holder"] != "ana", timeout=3)["holder"] != "ana"


def test_a_long_press_does_not_open_the_context_menu(duo: Duo) -> None:
    ana, _ = duo
    prevented = ana.page.evaluate(
        "() => !document.getElementById('ptt').dispatchEvent("
        "new Event('contextmenu', { bubbles: true, cancelable: true }))"
    )
    assert prevented


def test_hiding_the_page_lets_go_of_the_floor(duo: Duo) -> None:
    ana, bob = duo
    ana.page.dispatch_event("#ptt", "pointerdown")
    assert bob.until(lambda v: v["holder"] == "ana")["holder"] == "ana"
    ana.page.evaluate(
        "() => { Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true });"
        " document.dispatchEvent(new Event('visibilitychange')); }"
    )
    assert bob.until(lambda v: v["holder"] != "ana", timeout=3)["holder"] != "ana"
