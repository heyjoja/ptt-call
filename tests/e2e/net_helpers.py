"""Simulate network trouble in the page without touching its code."""

from playwright.sync_api import Page

# Remember every WebSocket the page opens, so a test can cut the meeting's one like a dropped network.
TRACK_SOCKETS_JS = """
window.__sockets = [];
const RealWebSocket = window.WebSocket;
window.WebSocket = class extends RealWebSocket {
  constructor(...args) { super(...args); window.__sockets.push(this); }
};
"""


def drop_connection(page: Page) -> None:
    """Close the page's connection to the meeting (not LiveKit's) the way a network drop would."""
    page.evaluate(
        "window.__sockets.filter((s) => s.url.includes('/ws/')).at(-1).close(4000)"
    )


def meeting_sockets(page: Page) -> int:
    """How many connections to the meeting this page has opened so far (a reconnect makes one more)."""
    return int(
        page.evaluate("window.__sockets.filter((s) => s.url.includes('/ws/')).length")
    )
