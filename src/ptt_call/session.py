"""One WebSocket connection: admission, message validation and dispatch."""

import asyncio
import time
from typing import Annotated, Literal, NamedTuple, Self

from fastapi import Path as PathParam
from fastapi import Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, model_validator
from starlette.websockets import WebSocketDisconnected

from ptt_call.audio_config import mint_token
from ptt_call.hub import Hub
from ptt_call.members import Msg, Send
from ptt_call.moderation import Command
from ptt_call.room import Room

NAME = r"^[A-Za-z0-9_-]{1,32}$"
NOT_FOUND, FORBIDDEN, NAME_TAKEN, ENDED = 4404, 4403, 4409, 4410
NEEDS = {  # fields each message type must carry
    "appoint": ("target",),
    "revoke": ("target",),
    "give": ("target",),
    "move": ("target", "index"),
    "remove": ("target",),
}
MODERATION = {"cut", "give", "move", "remove", "limits"}


class Member(NamedTuple):
    room: str
    user: str
    token: str | None = None


def member(
    room: Annotated[str, PathParam(pattern=NAME)],
    user: Annotated[str, Query(pattern=NAME)],
    token: Annotated[str | None, Query(pattern=NAME)] = None,
) -> Member:
    return Member(room, user, token)


class ClientMsg(BaseModel):
    type: Literal[
        "take", "release", "queue", "cancel", "beat",
        "appoint", "revoke", "cut", "give", "move", "remove", "limits", "end",
    ]  # fmt: skip
    target: str | None = Field(default=None, pattern=NAME)
    index: int | None = None
    turn: float | None = Field(default=None, gt=0)
    claim: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _has_what_the_message_needs(self) -> Self:
        if any(getattr(self, f) is None for f in NEEDS.get(self.type, ())):
            raise ValueError("missing field")
        if self.type == "limits" and self.turn is None and self.claim is None:
            raise ValueError("limits needs turn and/or claim")
        return self


async def _dispatch(room: Room, user: str, msg: ClientMsg) -> None:
    now, target = time.monotonic(), msg.target or ""
    if msg.type == "appoint":
        await room.appoint(user, target, now)
    elif msg.type == "revoke":
        await room.revoke(user, target, now)
    elif msg.type == "end":
        await room.mod.end(user, now)
    elif msg.type in MODERATION:
        cmd = Command(msg.type, target, msg.index or 0, msg.turn, msg.claim)
        await room.mod.run(user, cmd, now)
    else:
        await room.handle(user, msg.type, now)


async def _pump(ws: WebSocket, room: Room, user: str) -> None:
    while True:
        try:
            msg = ClientMsg.model_validate(await ws.receive_json())
        except ValueError:  # bad JSON or schema (pydantic errors subclass ValueError)
            await ws.send_json({"type": "error"})
            continue
        await _dispatch(room, user, msg)


def _refusal(hub: Hub, who: Member) -> int | None:
    if hub.get(who.room) is None:
        return NOT_FOUND
    if who.token and not hub.is_creator(who.room, who.token):
        return FORBIDDEN
    return None


def _sender(ws: WebSocket) -> Send:
    """Deliver messages to this socket; after `ended`, close it (ADR 0014)."""

    async def send(msg: Msg) -> None:
        await ws.send_json(msg)
        if msg["type"] == "ended":
            await ws.close(code=ENDED)

    return send


async def _admit(hub: Hub, ws: WebSocket, who: Member) -> Room | None:
    await ws.accept()
    if (code := _refusal(hub, who)) is not None:
        await ws.close(code=code)
        return None
    room = hub.rooms[who.room]
    try:
        await room.join(who.user, _sender(ws), time.monotonic())
    except ValueError:
        await ws.close(code=NAME_TAKEN)
        return None
    if who.token:  # verified by _refusal: this is the creator
        await room.claim_main(who.user, time.monotonic())
    return room


async def _send_audio(hub: Hub, ws: WebSocket, who: Member) -> None:
    if hub.audio:
        token = mint_token(hub.audio.cfg, who.room, who.user)
        cfg = hub.audio.cfg
        await ws.send_json(
            {"type": "audio", "url": cfg.url, "token": token, "bitrate": cfg.bitrate}
        )


async def serve(hub: Hub, ws: WebSocket, who: Member) -> None:
    room = await _admit(hub, ws, who)
    if room is None:
        return
    try:
        await _send_audio(hub, ws, who)
        await _pump(ws, room, who.user)
    except (
        WebSocketDisconnect,
        WebSocketDisconnected,
    ):  # the client left, or we closed it
        pass
    finally:
        # shield: cleanup must finish even if cancelled, or the floor could stay held
        await asyncio.shield(room.leave(who.user, time.monotonic()))
