"""FastAPI app: create meetings, WebSocket signaling for floor control, and the demo page."""

import asyncio
import logging
import os
import time
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, WebSocket

from ptt_call.archive import Archive
from ptt_call.hub import Hub
from ptt_call.livekit_gate import Audio
from ptt_call.meetings import add_meeting_routes
from ptt_call.pages import add_pages
from ptt_call.protocol import Member
from ptt_call.recording_livekit import LiveKitRecordings
from ptt_call.session import member, serve

log = logging.getLogger(__name__)


async def _ticker(hub: Hub, interval: float = 0.5) -> None:
    while True:
        await asyncio.sleep(interval)
        try:
            await hub.tick(time.monotonic())
        except Exception:  # the loop must outlive any bug: it also expires every turn
            log.exception("a tick failed; the loop keeps running")


def _lifespan(hub: Hub) -> Callable[[FastAPI], AbstractAsyncContextManager[None]]:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        task = asyncio.create_task(_ticker(hub))
        yield
        task.cancel()
        for room in hub.rooms.values():
            room.store.close()
        if hub.audio:
            await hub.audio.gate.close()
        if hub.recordings:
            await hub.recordings.close()

    return lifespan


def _env_limit(value: float | None, name: str, default: str) -> float:
    return value or float(os.environ.get(name, default))


def _data_dir() -> Path | None:
    """Where meetings are saved (ADR 0030). `PTT_DATA_DIR=` (empty) keeps them in memory only."""
    value = os.environ.get("PTT_DATA_DIR", "data")
    return Path(value) if value else None


def _add_routes(app: FastAPI, hub: Hub) -> None:
    @app.websocket("/ws/{room}")
    async def ws(websocket: WebSocket, who: Annotated[Member, Depends(member)]) -> None:
        await serve(hub, websocket, who)


def _configure(hub: Hub) -> None:
    """The settings that come from the environment rather than from the arguments."""
    hub.audio = Audio.from_env()
    hub.recordings = LiveKitRecordings.from_env(hub.audio.cfg if hub.audio else None)
    hub.archive = Archive.from_env()
    hub.data_dir = _data_dir()
    hub.empty_limit = _env_limit(None, "PTT_EMPTY_LIMIT", "120")
    hub.grace = _env_limit(None, "PTT_GRACE_LIMIT", "15")
    hub.signal_every = _env_limit(None, "PTT_SIGNAL_EVERY", "5")


def create_app(
    turn_limit: float | None = None,
    claim_limit: float | None = None,
    beat_limit: float | None = None,
) -> FastAPI:
    hub = Hub(
        _env_limit(turn_limit, "PTT_TURN_LIMIT", "60"),
        _env_limit(claim_limit, "PTT_CLAIM_LIMIT", "7"),
        _env_limit(beat_limit, "PTT_BEAT_LIMIT", "3"),
    )
    _configure(hub)
    app = FastAPI(lifespan=_lifespan(hub))
    app.state.hub = hub  # exposed for tests and diagnostics
    add_pages(app)
    add_meeting_routes(app, hub)
    _add_routes(app, hub)
    return app


app = create_app()
