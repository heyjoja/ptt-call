"""Measure what a page hears and try to publish against the server's lock (see audio.js)."""

from typing import Any

from tests.e2e.helpers import Client


def hear(client: Client) -> list[dict[str, Any]]:
    """One entry per speaker the page is hearing, with the bytes received so far."""
    return client.page.evaluate("window.pttAudio.stats()")  # type: ignore[no-any-return]


def force_publish(client: Client) -> str:
    """Bypass the UI and ask LiveKit to publish the microphone anyway."""
    return client.page.evaluate("window.pttAudio.forcePublish()")  # type: ignore[no-any-return]
