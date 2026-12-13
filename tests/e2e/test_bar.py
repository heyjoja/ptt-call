"""E2E: the button bar floats at the bottom centre with no box of its own; the right panel can be hidden (ADR 0039)."""

from typing import Any

import pytest
from playwright.sync_api import Browser

from tests.e2e.helpers import Client
from tests.e2e.test_scroll import BOX, WINDOWS, meeting, scroll_to

pytestmark = pytest.mark.e2e
LOOK = "(() => { const s = getComputedStyle(document.querySelector('.controls')); return [s.backgroundColor, s.backgroundImage, s.boxShadow, s.borderTopWidth]; })()"
DESKTOP: dict[str, Any] = {"viewport": {"width": 1400, "height": 800}}


@pytest.mark.parametrize("options", WINDOWS)
def test_the_bar_has_no_background_and_the_scroll_runs_behind_it(
    browser: Browser, base_url: str, options: dict[str, Any]
) -> None:
    ana = meeting(browser, base_url, options)
    page = ana.page
    assert page.evaluate(LOOK) == ["rgba(0, 0, 0, 0)", "none", "none", "0px"]
    scroll_to(page, "bottom")
    bar = page.evaluate(BOX, ".controls")
    last = page.evaluate(
        "[...document.querySelectorAll('#members .tile')].at(-1).getBoundingClientRect().bottom"
    )
    assert last <= bar["top"] + 1  # the last person can be scrolled above the buttons
    scroll_to(page, "top")
    first = page.evaluate(
        "document.querySelector('#members .tile').getBoundingClientRect().top"
    )
    assert first < page.evaluate(
        "innerHeight"
    )  # and the page itself still starts at the top
    ana.context.close()


def centre_and_bottom(page: Any) -> tuple[float, float, float]:
    bar, main = page.evaluate(BOX, ".controls"), page.evaluate(BOX, ".main")
    return (
        (bar["left"] + bar["right"]) / 2 - (main["left"] + main["right"]) / 2,
        main["bottom"] - bar["bottom"],
        main["right"] - main["left"],
    )


def test_the_bar_sits_at_the_bottom_centre_of_the_middle_and_follows_it(
    browser: Browser, base_url: str
) -> None:
    ana = meeting(browser, base_url, DESKTOP)
    page = ana.page
    off, gap, width = centre_and_bottom(page)
    assert abs(off) <= 2 and 0 <= gap <= 40
    page.click(
        "#side-toggle"
    )  # hide the right panel: the middle grows and the bar stays in its centre
    page.wait_for_function("!document.querySelector('.side').offsetParent")
    off2, gap2, width2 = centre_and_bottom(page)
    assert width2 > width + 200 and abs(off2) <= 2 and 0 <= gap2 <= 40
    page.click("#side-open")
    page.wait_for_function("!!document.querySelector('.side').offsetParent")
    ana.context.close()


def test_the_side_toggle_speaks_the_language(browser: Browser, base_url: str) -> None:
    ana = Client(browser.new_context(locale="es-ES", **DESKTOP), "ana")
    ana.join(base_url)
    assert (
        ana.page.get_attribute("#side-toggle", "aria-label")
        == "Ocultar el panel lateral"
    )
    ana.context.close()


@pytest.mark.parametrize("options", WINDOWS)
def test_the_glow_of_a_speaking_tile_is_not_cut_by_the_edge_of_the_scroll(
    browser: Browser, base_url: str, options: dict[str, Any]
) -> None:
    ana = meeting(browser, base_url, options)
    page = ana.page
    page.evaluate("document.querySelector('#members .tile').classList.add('speaking')")
    tile = page.evaluate(BOX, "#members .tile")
    scroll = page.evaluate(BOX, ".main-scroll")
    assert tile["left"] - scroll["left"] >= 20  # room for the glow on the left
    assert scroll["right"] - page.evaluate(BOX, "#members")["right"] >= 20
    assert (
        abs(tile["left"] - page.evaluate(BOX, ".top")["left"]) <= 1
    )  # and the page looks as before
    ana.context.close()


def test_speaking_tile_and_talk_button_have_only_the_glow_no_white_border(
    browser: Browser, base_url: str
) -> None:
    ana = meeting(browser, base_url, DESKTOP)
    page = ana.page
    page.evaluate(
        "document.querySelector('#members .tile').classList.add('speaking'); document.getElementById('ptt').classList.add('talking')"
    )
    shadow = "(s) => getComputedStyle(document.querySelector(s)).boxShadow"
    for selector in ("#members .tile.speaking .art", "#ptt"):
        value = page.evaluate(shadow, selector)
        assert "70, 220, 255" in value and "255, 255, 255" not in value, selector
    ana.context.close()
