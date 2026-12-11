"""Thin wrapper around a Playwright page for the demo UI."""

import time
from collections.abc import Callable
from typing import Any

from playwright.sync_api import BrowserContext, ConsoleMessage

VIEW_JS = """() => ({
  holder: document.getElementById('holder').textContent,
  timer: document.getElementById('timer').textContent,
  status: document.getElementById('status').textContent,
  ptt: document.getElementById('ptt').textContent,
  pttClass: document.getElementById('ptt').className,
  queueBtn: document.querySelector('button#queue')?.textContent,
  queueItems: [...document.querySelectorAll('ol li')].map(li => li.textContent),
  members: [...document.querySelectorAll('#members li')].map(li => li.textContent),
  count: document.getElementById('count').textContent,
})"""
BLUR_JS = "window.dispatchEvent(new Event('blur'))"
DROP_BEATS_JS = """() => { const send = WebSocket.prototype.send;
  WebSocket.prototype.send = function (d) { return String(d).includes('beat') ? undefined : send.call(this, d); }; }"""

View = dict[str, Any]


class Client:
    def __init__(self, context: BrowserContext, name: str) -> None:
        self.context, self.name = context, name
        self.page = context.new_page()
        self.errors: list[str] = []
        self.page.on("pageerror", lambda e: self.errors.append(f"{name}: {e}"))
        self.page.on("console", self._log_error)

    def _log_error(self, msg: ConsoleMessage) -> None:
        if msg.type == "error":
            self.errors.append(f"{self.name}: {msg.text}")

    def join(self, base_url: str, room: str | None = None) -> str:
        """Join `room`, or create a new meeting first (room=None). Returns the meeting code."""
        self.page.goto(base_url)
        if room is None:
            self.page.click("#create")
            self.page.wait_for_function("document.getElementById('room').value !== ''")
            room = self.page.input_value("#room")
        else:
            self.page.fill("#room", room)
        self.page.fill("#user", self.name)
        self.page.click("#join button")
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
