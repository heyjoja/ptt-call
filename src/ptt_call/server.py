"""FastAPI app: create meetings, WebSocket signaling for floor control, and the demo page."""

import asyncio
import logging
import os
import time
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, WebSocket

from ptt_call.hub import Hub
from ptt_call.livekit_gate import Audio
from ptt_call.pages import add_pages
from ptt_call.protocol import Member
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
        if hub.audio:
            await hub.audio.gate.close()

    return lifespan


def _env_limit(value: float | None, name: str, default: str) -> float:
    return value or float(os.environ.get(name, default))


def _add_routes(app: FastAPI, hub: Hub) -> None:
    @app.post("/meetings")
    async def create_meeting() -> dict[str, str]:
        code, token = hub.create(time.monotonic())
        return {"code": code, "token": token}

    @app.websocket("/ws/{room}")
    async def ws(websocket: WebSocket, who: Annotated[Member, Depends(member)]) -> None:
        await serve(hub, websocket, who)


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
    hub.audio = Audio.from_env()
    hub.empty_limit = _env_limit(None, "PTT_EMPTY_LIMIT", "120")
    hub.grace = _env_limit(None, "PTT_GRACE_LIMIT", "15")
    app = FastAPI(lifespan=_lifespan(hub))
    app.state.hub = hub  # exposed for tests and diagnostics
    add_pages(app)
    _add_routes(app, hub)
    return app


app = create_app()
