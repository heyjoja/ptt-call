"""E2E: the blocks of the right panel (queue, moderator tools, rules) are spaced and padded alike (ADR 0043)."""

from typing import Any

import pytest
from playwright.sync_api import Browser

from tests.e2e.helpers import Client

pytestmark = pytest.mark.e2e
TOP_BOTTOM = "(s) => { const r = document.querySelector(s).getBoundingClientRect(); return [r.top, r.bottom]; }"
PADDING = "(s) => getComputedStyle(document.querySelector(s)).padding"
EMPTY = "(s) => getComputedStyle(document.querySelector(s), '::before').padding"


def test_the_queue_the_moderator_tools_and_the_rules_are_equally_spaced(
    browser: Browser, base_url: str
) -> None:
    ana = Client(browser.new_context(viewport={"width": 1400, "height": 900}), "ana")
    ana.join(base_url)
    page: Any = ana.page
    page.wait_for_selector("#mod-panel", state="visible")
    queue, panel = (
        page.evaluate(TOP_BOTTOM, "#queue-list"),
        page.evaluate(TOP_BOTTOM, "#mod-panel"),
    )
    rules = page.evaluate(TOP_BOTTOM, ".side .rules")
    first, second = panel[0] - queue[1], rules[0] - panel[1]
    assert first == second and first >= 12  # the same space between each pair of blocks
    assert page.evaluate(EMPTY, "#queue-list") == page.evaluate(
        PADDING, "#mod-panel"
    )  # and the same padding inside
    ana.context.close()
