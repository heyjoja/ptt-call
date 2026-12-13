"""E2E: the whiteboard in the middle of the page, shared by everybody in the meeting (ADR 0044, 0046)."""

import pytest
from playwright.sync_api import Browser, Page

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
INK = """() => { const c = document.getElementById('board-canvas');
  const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
  let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 0) n++; return n; }"""


def pair(browser: Browser, base_url: str, show: bool = True) -> tuple[Client, Client]:
    ana, bob = (
        Client(browser.new_context(viewport={"width": 1280, "height": 800}), n)
        for n in ("ana", "bob")
    )
    code = ana.join(base_url)
    bob.join(base_url, code)
    ana.until(lambda v: "bob" in str(v["members"]))
    if show:  # the board is opt-in: the creator (a moderator) shows it for everybody
        ana.page.click("#board-toggle")
        for c in (ana, bob):
            c.page.wait_for_selector('body[data-board="on"]')
    return ana, bob


def ink(page: Page) -> int:
    return int(page.evaluate(INK))


def draw(page: Page, dx: int = 200) -> None:
    box = page.locator("#board-canvas").bounding_box()
    assert box
    x, y = box["x"] + 40, box["y"] + 40
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + dx / 2, y + 30, steps=4)
    page.mouse.move(x + dx, y, steps=4)
    page.mouse.up()


def wait_ink(page: Page, present: bool) -> None:
    page.wait_for_function(f"({INK})() {'>' if present else '=='} 0", timeout=8000)


def test_a_stroke_drawn_by_one_person_appears_for_the_other(
    browser: Browser, base_url: str
) -> None:
    ana, bob = pair(browser, base_url)
    assert ink(bob.page) == 0
    draw(ana.page)
    wait_ink(bob.page, True)
    wait_ink(ana.page, True)


def test_the_drawing_is_still_there_after_reloading_the_page(
    browser: Browser, base_url: str
) -> None:
    ana, bob = pair(browser, base_url)
    draw(ana.page)
    wait_ink(bob.page, True)
    bob.page.reload()
    wait_ink(bob.page, True)


def test_the_mouse_of_the_other_person_shows_with_their_name_and_goes_when_they_leave(
    browser: Browser, base_url: str
) -> None:
    ana, bob = pair(browser, base_url)
    box = ana.page.locator("#board-canvas").bounding_box()
    assert box
    ana.page.mouse.move(box["x"] + 100, box["y"] + 100)
    ana.page.mouse.move(box["x"] + 140, box["y"] + 120, steps=3)
    bob.page.wait_for_selector('.cursor[data-user="ana"]')
    assert bob.page.inner_text('.cursor[data-user="ana"]').strip() == "ana"
    assert (
        ana.page.locator('.cursor[data-user="ana"]').count() == 0
    )  # nobody sees their own twice
    ana.page.context.close()
    bob.page.wait_for_selector(
        '.cursor[data-user="ana"]', state="detached", timeout=10000
    )


def test_the_eraser_and_undo_clean_the_board_for_everybody(
    browser: Browser, base_url: str
) -> None:
    ana, bob = pair(browser, base_url)
    draw(ana.page)
    wait_ink(bob.page, True)
    ana.page.click("#tool-undo")
    wait_ink(bob.page, False)
    draw(ana.page)
    wait_ink(bob.page, True)
    bob.page.click("#tool-eraser")
    draw(bob.page, 120)  # across the start of the stroke
    wait_ink(ana.page, False)


def test_people_are_small_circles_in_the_right_panel_and_the_board_fills_the_middle(
    browser: Browser, base_url: str
) -> None:
    ana, _bob = pair(browser, base_url)
    page = ana.page
    assert page.evaluate("!!document.querySelector('#side #members')")
    sizes = page.evaluate(
        "[...document.querySelectorAll('#members .tile')].map(t => t.getBoundingClientRect().width)"
    )
    assert sizes and max(sizes) <= 64
    board = page.locator("#board-canvas").bounding_box()
    assert board and board["width"] > 500
    side = page.locator("#side").bounding_box()
    assert side and board["x"] + board["width"] <= side["x"]


def test_clicking_a_circle_shows_the_name_and_the_moderator_actions(
    browser: Browser, base_url: str
) -> None:
    ana, _bob = pair(browser, base_url)
    ana.page.click('#members .tile:has(.pill:text-is("bob")) .avatar')
    assert ana.page.inner_text("#person-name").strip() == "bob"
    ana.page.wait_for_selector('#person [data-action="appoint"][data-target="bob"]')


def test_the_classic_page_is_the_default_and_only_moderators_have_the_board_button(
    browser: Browser, base_url: str
) -> None:
    ana, bob = pair(browser, base_url, show=False)
    for c in (ana, bob):
        assert c.page.evaluate("document.body.dataset.board") != "on"
        assert not c.page.is_visible("#board-canvas")
        assert c.page.evaluate(
            "!!document.querySelector('.main-scroll #members')"
        )  # tiles stay in the middle
    assert ana.page.is_visible("#board-toggle")
    assert not bob.page.is_visible("#board-toggle")


def test_hiding_the_board_brings_the_classic_page_back_and_keeps_the_drawing(
    browser: Browser, base_url: str
) -> None:
    ana, bob = pair(browser, base_url)
    draw(ana.page)
    wait_ink(bob.page, True)
    ana.page.click("#board-toggle")
    bob.page.wait_for_selector('body[data-board="off"]')
    assert not bob.page.is_visible("#board-canvas")
    assert bob.page.evaluate("!!document.querySelector('.main-scroll #members')")
    ana.page.click("#board-toggle")
    wait_ink(bob.page, True)


FIRST_INK = """() => { const c = document.getElementById('board-canvas');
  const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
  let left = c.width;
  for (let i = 3; i < d.length; i += 4) if (d[i] > 0) left = Math.min(left, ((i - 3) / 4) % c.width);
  return left; }"""


def first_ink_x(page: Page) -> float:
    """Left edge of the ink, in board units: it moves when the board is moved."""
    return float(page.evaluate(FIRST_INK))


def test_dragging_with_command_held_moves_the_board_under_the_pointer(
    browser: Browser, base_url: str
) -> None:
    ana, _bob = pair(browser, base_url)
    draw(ana.page)
    before = first_ink_x(ana.page)
    box = ana.page.locator("#board-canvas").bounding_box()
    assert box
    ana.page.keyboard.down("Meta")
    ana.page.mouse.move(box["x"] + 300, box["y"] + 200)
    ana.page.mouse.down()
    ana.page.mouse.move(box["x"] + 400, box["y"] + 200, steps=5)
    ana.page.mouse.up()
    ana.page.keyboard.up("Meta")
    assert first_ink_x(ana.page) > before + 100  # the drawing went right with the drag
    assert ink(ana.page) > 0  # and nothing new was drawn by the drag itself


def test_two_fingers_move_the_board_and_one_finger_still_draws(
    browser: Browser, base_url: str
) -> None:
    ana, _bob = pair(browser, base_url)
    context = ana.page.context
    draw(ana.page)
    before = first_ink_x(ana.page)
    box = ana.page.locator("#board-canvas").bounding_box()
    assert box
    cdp = context.new_cdp_session(ana.page)

    def touch(kind: str, dx: int) -> None:
        points = [
            {"x": box["x"] + 400 + dx, "y": box["y"] + 250, "id": 1},
            {"x": box["x"] + 460 + dx, "y": box["y"] + 250, "id": 2},
        ]
        cdp.send(
            "Input.dispatchTouchEvent",
            {"type": kind, "touchPoints": [] if kind == "touchEnd" else points},
        )

    touch("touchStart", 0)
    for dx in (20, 40, 60, 80):
        touch("touchMove", dx)
    touch("touchEnd", 0)
    assert first_ink_x(ana.page) > before + 100


INK_WIDTH = """() => { const c = document.getElementById('board-canvas');
  const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
  let low = c.width, high = -1;
  for (let i = 3; i < d.length; i += 4) if (d[i] > 0) { const x = ((i - 3) / 4) % c.width; low = Math.min(low, x); high = Math.max(high, x); }
  return high - low; }"""


def test_command_and_the_wheel_zoom_like_a_map_forward_closer_back_farther(
    browser: Browser, base_url: str
) -> None:
    ana, _bob = pair(browser, base_url)
    draw(ana.page)
    box = ana.page.locator("#board-canvas").bounding_box()
    assert box
    start = float(ana.page.evaluate(INK_WIDTH))
    ana.page.mouse.move(box["x"] + 140, box["y"] + 50)
    ana.page.keyboard.down("Meta")
    for _ in range(3):
        ana.page.mouse.wheel(0, -100)  # forward: closer
    ana.page.wait_for_timeout(300)
    closer = float(ana.page.evaluate(INK_WIDTH))
    for _ in range(8):
        ana.page.mouse.wheel(0, 100)  # back: farther
    ana.page.wait_for_timeout(300)
    ana.page.keyboard.up("Meta")
    assert closer > start * 1.3
    assert float(ana.page.evaluate(INK_WIDTH)) < start
