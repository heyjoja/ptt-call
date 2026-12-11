"""FastAPI app: WebSocket signaling for floor control + the demo page."""

import asyncio
import os
import time
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal, NamedTuple

from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
from fastapi import Path as PathParam
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ptt_call.hub import Hub
from ptt_call.room import Room

NAME = r"^[A-Za-z0-9_-]{1,32}$"
INDEX = Path(__file__).parent / "static" / "index.html"


class ClientMsg(BaseModel):
    type: Literal["take", "release", "queue", "cancel", "beat"]


async def _pump(ws: WebSocket, room: Room, user: str) -> None:
    while True:
        try:
            msg = ClientMsg.model_validate(await ws.receive_json())
        except ValueError:  # bad JSON or schema (pydantic errors subclass ValueError)
            await ws.send_json({"type": "error"})
            continue
        await room.handle(user, msg.type, time.monotonic())


async def _ticker(hub: Hub, interval: float = 0.5) -> None:
    while True:
        await asyncio.sleep(interval)
        await hub.tick(time.monotonic())


class Member(NamedTuple):
    room: str
    user: str


async def _serve(hub: Hub, ws: WebSocket, who: Member) -> None:
    room, user = who
    await ws.accept()
    try:
        await hub.room(room).join(user, ws.send_json, time.monotonic())
    except ValueError:
        await ws.close(code=4409)
        return
    try:
        await _pump(ws, hub.room(room), user)
    except WebSocketDisconnect:
        pass
    finally:
        # shield: cleanup must finish even if this handler is cancelled, or the floor could stay held
        await asyncio.shield(hub.leave(room, user, time.monotonic()))


def _lifespan(hub: Hub) -> Callable[[FastAPI], AbstractAsyncContextManager[None]]:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        task = asyncio.create_task(_ticker(hub))
        yield
        task.cancel()

    return lifespan


def _env_limit(value: float | None, name: str, default: str) -> float:
    return value or float(os.environ.get(name, default))


def _add_routes(app: FastAPI, hub: Hub) -> None:
    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(INDEX)

    @app.websocket("/ws/{room}")
    async def ws(
        websocket: WebSocket,
        room: Annotated[str, PathParam(pattern=NAME)],
        user: Annotated[str, Query(pattern=NAME)],
    ) -> None:
        await _serve(hub, websocket, Member(room, user))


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
    app = FastAPI(lifespan=_lifespan(hub))
    _add_routes(app, hub)
    return app


app = create_app()
