"""Measure what a page hears and try to publish against the server's lock (see audio.js)."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from livekit import api

from tests.e2e.helpers import Client


def hear(client: Client) -> list[dict[str, Any]]:
    """One entry per speaker the page is hearing, with the bytes received so far."""
    return client.page.evaluate("window.pttAudio.stats()")  # type: ignore[no-any-return]


def force_publish(client: Client) -> str:
    """Bypass the UI and ask LiveKit to publish the microphone anyway."""
    return client.page.evaluate("window.pttAudio.forcePublish()")  # type: ignore[no-any-return]


def livekit_rooms(env: dict[str, str]) -> list[str]:
    """Names of the rooms that currently exist in LiveKit (the server's own view)."""

    async def fetch() -> list[str]:
        lk = api.LiveKitAPI(
            env["LIVEKIT_URL"], env["LIVEKIT_API_KEY"], env["LIVEKIT_API_SECRET"]
        )
        try:
            return [
                r.name for r in (await lk.room.list_rooms(api.ListRoomsRequest())).rooms
            ]
        finally:
            await lk.aclose()

    with ThreadPoolExecutor(
        1
    ) as pool:  # Playwright's sync API already owns this thread's loop
        return pool.submit(asyncio.run, fetch()).result()


def connected(*clients: Client) -> None:
    """Wait until every page is connected to LiveKit."""
    for client in clients:
        view = client.until(
            lambda v: v["audio"].startswith("Audio: connected"), timeout=15
        )
        assert view["audio"].startswith("Audio: connected"), view["audio"]
