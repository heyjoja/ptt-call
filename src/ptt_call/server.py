"""FastAPI app: create meetings, WebSocket signaling for floor control, and the demo page."""

import asyncio
import os
import time
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, WebSocket
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ptt_call.hub import Hub
from ptt_call.livekit_gate import Audio
from ptt_call.session import Member, member, serve

STATIC = Path(__file__).parent / "static"
INDEX = STATIC / "index.html"


async def _ticker(hub: Hub, interval: float = 0.5) -> None:
    while True:
        await asyncio.sleep(interval)
        await hub.tick(time.monotonic())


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
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(INDEX)

    @app.post("/meetings")
    async def create_meeting() -> dict[str, str]:
        code, token = hub.create()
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
    app = FastAPI(lifespan=_lifespan(hub))
    app.state.hub = hub  # exposed for tests and diagnostics
    _add_routes(app, hub)
    return app


app = create_app()
