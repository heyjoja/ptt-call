"""Thin wrapper around a Playwright page for the demo UI."""

import time
from collections.abc import Callable
from typing import Any

from playwright.sync_api import BrowserContext, ConsoleMessage

from tests.e2e.net_helpers import TRACK_SOCKETS_JS

VIEW_JS = """() => ({
  holder: document.getElementById('holder').textContent,
  timer: document.getElementById('timer').textContent,
  status: document.getElementById('status').textContent,
  ptt: document.getElementById('ptt').textContent,
  pttClass: document.getElementById('ptt').className,
  queueBtn: document.querySelector('button#queue')?.getAttribute('aria-label'),
  queueItems: [...document.querySelectorAll('ol li')].map(li => li.firstChild.textContent),
  members: [...document.querySelectorAll('#members li')].map(li => li.firstChild.textContent),
  panel: !document.getElementById('mod-panel').hidden,
  actions: [...document.querySelectorAll('[data-action]')].filter(b => b.offsetParent !== null).map(b => b.dataset.action + ':' + (b.dataset.target || '')),
  limitsInfo: document.getElementById('limits-info').textContent,
  audio: document.getElementById('audio-status').textContent,
  count: document.getElementById('count').textContent,
  stageTitle: document.getElementById('stage-title')?.textContent,
  view: document.body.dataset.view,
})"""
BLUR_JS = "window.dispatchEvent(new Event('blur'))"
DROP_BEATS_JS = """() => { const send = WebSocket.prototype.send;
  WebSocket.prototype.send = function (d) { return String(d).includes('beat') ? undefined : send.call(this, d); }; }"""

View = dict[str, Any]


class Client:
    def __init__(self, context: BrowserContext, name: str) -> None:
        self.context, self.name = context, name
        self.page = context.new_page()
        self.page.add_init_script(TRACK_SOCKETS_JS)
        self.page.set_default_timeout(8000)  # fail fast instead of Playwright's 30 s
        self.code = ""
        self.errors: list[str] = []
        self.page.on("pageerror", lambda e: self.errors.append(f"{name}: {e}"))
        self.page.on("console", self._log_error)

    def _log_error(self, msg: ConsoleMessage) -> None:
        if msg.type == "error":
            self.errors.append(f"{self.name}: {msg.text}")

    def join(self, base_url: str, room: str | None = None) -> str:
        """Join `room`, or create a new meeting first (room=None). Returns the meeting code."""
        self.page.goto(base_url)
        self.page.fill("#user", self.name)
        if room is None:
            self.page.click(
                "#create-open"
            )  # opens the creation form (rules start at 60 s and 7 s)...
            self.page.fill(
                "#new-claim", "2"
            )  # ...the E2E suite wants a short claim window
            self.page.check(
                "#new-mode-ptt"
            )  # the suites test the floor; a new meeting starts open by default (ADR 0124)
            self.page.click("#create")  # creates the meeting and walks the creator in
            self.page.wait_for_function("document.body.dataset.view === 'live'")
            room = self.page.input_value("#room")
        else:
            self.page.fill("#room", room)
            self.page.click("#join button")
        self.code = room
        return room

    def view(self) -> View:
        return self.page.evaluate(VIEW_JS)  # type: ignore[no-any-return]

    def until(self, cond: Callable[[View], bool], timeout: float = 10.0) -> View:
        end = time.monotonic() + timeout
        while time.monotonic() < end and not cond(self.view()):
            self.page.wait_for_timeout(100)
        return self.view()

    def press(self) -> None:
        self.page.keyboard.down("Space")

    def release(self) -> None:
        self.page.keyboard.up("Space")

    def request(self) -> None:
        self.page.click("button#queue")

    def act(self, action: str, target: str = "", index: str = "") -> None:
        """Click a moderation button (see data-action / data-target / data-index in the page)."""
        selector = f'[data-action="{action}"]'
        selector += f'[data-target="{target}"]' if target else ""
        selector += f'[data-index="{index}"]' if index else ""
        self.page.click(selector)
