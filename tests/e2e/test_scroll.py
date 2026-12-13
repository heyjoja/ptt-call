"""E2E: the centre of the page scrolls as one piece, only downwards; the button bar never moves; nothing hides (ADR 0038)."""

from typing import Any

import pytest
from playwright.sync_api import Browser, Page, Playwright

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
MANY = "(n) => { const list = document.getElementById('members'); for (let i = 0; i < n; i++) list.append(list.firstElementChild.cloneNode(true)); }"
BOX = "(s) => { const r = document.querySelector(s).getBoundingClientRect(); return { top: r.top, bottom: r.bottom, left: r.left, right: r.right }; }"
# The drawing tools scroll sideways on purpose (ADR 0044), so they are not counted.
SCROLLERS = "[...document.querySelectorAll('.main-scroll *')].filter((e) => !e.classList.contains('board-tools') &&  (['auto', 'scroll'].includes(getComputedStyle(e).overflowY) || ['auto', 'scroll'].includes(getComputedStyle(e).overflowX))).length"
OVERLAPS = """(selectors) => {
  const boxes = selectors.flatMap((s) => [...document.querySelectorAll(s)]).map((e) => [e.id || e.className, e.getBoundingClientRect()]).filter(([, r]) => r.width > 0 && r.height > 0);
  const hits = [];
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const [a, b] = [boxes[i][1], boxes[j][1]];
    if (a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1) hits.push([boxes[i][0], boxes[j][0]]);
  }
  return hits;
}"""
WINDOWS = [
    pytest.param({"viewport": {"width": 1400, "height": 800}}, id="desktop"),
    pytest.param({"viewport": {"width": 900, "height": 600}}, id="narrow-desktop"),
    pytest.param({"viewport": {"width": 640, "height": 400}}, id="zoomed-200"),
    pytest.param(
        {
            "viewport": {"width": 360, "height": 640},
            "is_mobile": True,
            "has_touch": True,
        },
        id="small-phone",
    ),
]


def meeting(
    browser: Browser, base_url: str, options: dict[str, Any], locale: str = "en-US"
) -> Client:
    ana = Client(browser.new_context(locale=locale, **options), "ana")
    ana.join(base_url)
    ana.page.wait_for_selector("#ptt", state="attached")
    ana.page.evaluate(MANY, 24)  # enough people to need a lot of scrolling
    return ana


def scroll_to(page: Page, where: str) -> None:
    page.evaluate(
        f"document.querySelector('.main-scroll').scrollTop = {'0' if where == 'top' else '1e9'}"
    )


@pytest.mark.parametrize("options", WINDOWS)
def test_the_centre_scrolls_only_vertically_and_nothing_inside_it_scrolls_by_itself(
    browser: Browser, base_url: str, options: dict[str, Any]
) -> None:
    ana = meeting(browser, base_url, options)
    page = ana.page
    info = page.evaluate(
        "(() => { const s = document.querySelector('.main-scroll'); const c = getComputedStyle(s); return { y: c.overflowY, x: c.overflowX, tall: s.scrollHeight > s.clientHeight, wide: s.scrollWidth > s.clientWidth }; })()"
    )
    assert info == {"y": "auto", "x": "hidden", "tall": True, "wide": False}
    scroll_to(page, "bottom")
    assert page.evaluate("document.querySelector('.main-scroll').scrollTop") > 0
    page.evaluate("document.querySelector('.main-scroll').scrollLeft = 80")
    assert (
        page.evaluate("document.querySelector('.main-scroll').scrollLeft") == 0
    )  # sideways is not possible
    assert (
        page.evaluate(SCROLLERS) == 0
    )  # the stage, the list and the tiles are never scroll boxes of their own
    assert page.evaluate(
        "[document.documentElement.scrollHeight - innerHeight, document.documentElement.scrollWidth - innerWidth]"
    ) == [0, 0]
    ana.context.close()


@pytest.mark.parametrize("options", WINDOWS)
def test_the_button_bar_never_moves_and_the_last_things_are_not_hidden_under_it(
    browser: Browser, base_url: str, options: dict[str, Any]
) -> None:
    ana = meeting(browser, base_url, options)
    page = ana.page
    scroll_to(page, "top")
    bar_top = page.evaluate(BOX, ".controls")
    ptt_top = page.evaluate(BOX, "#ptt")
    scroll_to(page, "bottom")
    assert (
        page.evaluate(BOX, ".controls") == bar_top
        and page.evaluate(BOX, "#ptt") == ptt_top
    )  # fixed in place
    height = page.evaluate("innerHeight")
    assert 0 <= bar_top["top"] and bar_top["bottom"] <= height  # and always in view
    last_tile = page.evaluate(
        "(() => { const r = [...document.querySelectorAll('#members .tile')].at(-1).getBoundingClientRect(); return r.bottom; })()"
    )
    assert (
        last_tile <= bar_top["top"] + 1
    )  # the last person is above the bar, not under it
    ana.context.close()


@pytest.mark.parametrize("options", WINDOWS)
def test_the_parts_of_a_tile_never_hide_one_another(
    browser: Browser, base_url: str, options: dict[str, Any]
) -> None:
    ana = meeting(browser, base_url, options, locale="es-ES")  # the longest words
    hits = ana.page.evaluate(
        OVERLAPS,
        [
            "#members .tile:first-child .tags",
            "#members .tile:first-child .avatar",
            "#members .tile:first-child .pill",
            "#members .tile:first-child .signal",
        ],
    )
    assert hits == [], hits
    ana.context.close()


@pytest.mark.parametrize("options", WINDOWS)
def test_the_stage_shows_all_of_its_words_with_nothing_over_anything(
    browser: Browser, base_url: str, options: dict[str, Any]
) -> None:
    ana = meeting(browser, base_url, options, locale="es-ES")
    ana.page.wait_for_function(
        "document.getElementById('stage-title').textContent !== ''"
    )
    hits = ana.page.evaluate(
        OVERLAPS,
        [
            "#stage-date",
            "#stage-avatar",
            "#stage-title",
            "#stage-hint",
            ".stage-pill",
            "#timer",
            "#enable-sound",
        ],
    )
    assert hits == [], hits
    assert (
        ana.page.evaluate(
            "(() => { const s = document.querySelector('.stage'); return s.scrollHeight - s.clientHeight; })()"
        )
        <= 1
    )  # nothing cut off
    ana.context.close()


@pytest.mark.parametrize("options", WINDOWS)
def test_neither_side_of_the_page_can_scroll_sideways(
    browser: Browser, base_url: str, options: dict[str, Any]
) -> None:
    ana = meeting(browser, base_url, options, locale="es-ES")
    sides = ana.page.evaluate(
        "['.main-scroll', '.side'].map((s) => { const e = document.querySelector(s); return [getComputedStyle(e).overflowX, e.scrollWidth - e.clientWidth]; })"
    )
    assert sides == [["hidden", 0], ["hidden", 0]], sides
    ana.context.close()


def test_the_phone_keeps_the_bar_fixed_to_the_screen(
    browser: Browser, pw: Playwright, base_url: str
) -> None:
    ana = Client(browser.new_context(**pw.devices["iPhone 13"]), "ana")
    ana.join(base_url)
    ana.page.evaluate(MANY, 24)
    assert (
        ana.page.evaluate(
            "getComputedStyle(document.querySelector('.controls')).position"
        )
        == "fixed"
    )
    ana.context.close()


def test_on_a_computer_the_bar_does_not_scroll_with_the_page(
    browser: Browser, base_url: str
) -> None:
    ana = meeting(browser, base_url, {"viewport": {"width": 1400, "height": 800}})
    inside_scroller = ana.page.evaluate(
        "document.querySelector('.main-scroll').contains(document.querySelector('.controls'))"
    )
    assert inside_scroller is False  # it is outside the part that moves
    ana.context.close()
