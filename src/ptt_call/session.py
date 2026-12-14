"""One WebSocket connection: admission, message validation and dispatch."""

import asyncio
import time
from typing import Annotated, Any, Literal, Self

from fastapi import Path as PathParam
from fastapi import Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field, model_validator
from starlette.websockets import WebSocketDisconnected

from ptt_call.admission import Admitted, admit
from ptt_call.audio_config import mint_token
from ptt_call.board_msg import BOARD, BOARD_NEEDS, BoardFields
from ptt_call.hub import Hub
from ptt_call.moderation import Command
from ptt_call.protocol import Member, clean_name
from ptt_call.room import Room
from ptt_call.snapshots import announce

NEEDS = {  # fields each message type must carry
    "appoint": ("target",),
    "revoke": ("target",),
    "give": ("target",),
    "move": ("target", "index"),
    "duplex": ("on",),
    "board": ("on",),
    "aimee": ("text",),
    "snapshot": ("image",),
    "sig": ("q",),
    "remove": ("target",),
}
MODERATION = {"cut", "give", "move", "remove", "limits", "duplex", "board"}


class JoinParams(BaseModel):
    # Checked in `admission`, so a bad value gets a close code with a reason instead of a bare 403.
    user: str = Field(default="", max_length=100)
    token: str | None = Field(default=None, max_length=100)  # creator token
    resume: str | None = Field(default=None, max_length=100)  # session token (ADR 0017)
    session: bool = False  # ask for a resume token


def member(
    room: Annotated[str, PathParam(max_length=100)],
    params: Annotated[JoinParams, Query()],
) -> Member:
    return Member(
        room, clean_name(params.user), params.token, params.resume, params.session
    )


class ClientMsg(BoardFields):
    type: Literal[
        "take", "release", "queue", "cancel", "beat", "ping", "sig",
        "appoint", "revoke", "cut", "give", "move", "remove", "limits", "duplex", "end",
        "wb_pts", "wb_stroke", "wb_erase", "wb_undo", "cursor", "board", "aimee", "aimee_stop", "snapshot",
    ]  # fmt: skip
    target: str | None = Field(
        default=None, max_length=100
    )  # looked up among the members, never trusted
    index: int | None = None
    text: str | None = Field(
        default=None, max_length=300
    )  # aimee: the command a moderator spoke
    image: str | None = Field(
        default=None, max_length=2_100_000
    )  # snapshot: a JPEG in base64, about 1.5 MB at most (ADR 0063)
    turn: float | None = Field(default=None, gt=0)
    claim: float | None = Field(default=None, gt=0)
    on: bool | None = None  # duplex: open or close the microphones
    q: Literal[0, 1] | None = (
        None  # sig: the person's own verdict on their signal, 1 good and 0 bad
    )
    id: int | None = Field(
        default=None, ge=0
    )  # ping: echoed back so the client can time that very ping
    rtt: float | None = Field(
        default=None, ge=0, le=60000
    )  # ping: the client's measured round trip, in ms

    @model_validator(mode="after")
    def _has_what_the_message_needs(self) -> Self:
        needs = NEEDS.get(self.type) or BOARD_NEEDS.get(self.type, ())
        if any(getattr(self, f) is None for f in needs):
            raise ValueError("missing field")
        if self.type == "limits" and self.turn is None and self.claim is None:
            raise ValueError("limits needs turn and/or claim")
        return self


async def _dispatch(room: Room, user: str, msg: ClientMsg) -> None:
    now, target = time.monotonic(), msg.target or ""
    if msg.type in ("aimee", "aimee_stop"):
        await room.agent_calls.handle(user, msg.type, msg.text or "")
    elif msg.type == "snapshot":
        name = room.snapshots.save(user, msg.image or "", now)
        await announce(room, user, name, msg.target)
    elif msg.type in BOARD:
        await room.relay.act(user, msg.model_dump(exclude_none=True))
    elif msg.type == "appoint":
        await room.appoint(user, target, now)
    elif msg.type == "revoke":
        await room.revoke(user, target, now)
    elif msg.type == "end":
        await room.mod.end(user, now)
    elif msg.type in MODERATION:
        cmd = Command(
            msg.type, target, msg.index or 0, msg.turn, msg.claim, bool(msg.on)
        )
        await room.mod.run(user, cmd, now)
    else:
        await room.handle(user, msg.type, now)


def _heartbeat(room: Room, user: str, msg: ClientMsg) -> dict[str, Any] | None:
    """A ping tells a live link from a dead one (ADR 0024) and how slow it is (ADR 0031); a sig is the signal bit (0032)."""
    now = time.monotonic()
    if msg.type == "sig":
        room.signals.note(user, msg.q, now)
        return None  # no answer: the room hears about it only if the level changed
    room.links.note(user, msg.rtt)
    room.signals.heard(user, now)
    return {"type": "pong", "id": msg.id}


async def _pump(ws: WebSocket, room: Room, user: str) -> None:
    while True:
        try:
            msg = ClientMsg.model_validate(await ws.receive_json())
        except ValueError:  # bad JSON or schema (pydantic errors subclass ValueError)
            await ws.send_json({"type": "error"})
            continue
        if msg.type in ("ping", "sig"):
            if reply := _heartbeat(room, user, msg):
                await ws.send_json(reply)
            continue
        await _dispatch(room, user, msg)


async def _send_audio(hub: Hub, ws: WebSocket, who: Member) -> None:
    if hub.audio:
        role = hub.rooms[who.room].roles.by_user.get(who.user, "participant")
        token = mint_token(hub.audio.cfg, who, role)
        cfg = hub.audio.cfg
        await ws.send_json(
            {"type": "audio", "url": cfg.url, "token": token, "bitrate": cfg.bitrate}
        )


async def _send_session(ws: WebSocket, admitted: Admitted) -> None:
    if admitted.fresh:
        message = {
            "type": "session",
            "resume": admitted.resume,
            "grace": admitted.room.grace,
            "beat": admitted.room.signals.beat,
        }
        await ws.send_json(message)


async def _send_signals(ws: WebSocket, room: Room) -> None:
    """Everyone's level, once, for someone who just arrived; after this only changes are sent."""
    if levels := room.signals.levels(time.monotonic()):
        await ws.send_json({"type": "signal", "levels": levels})


async def _send_board(ws: WebSocket, room: Room) -> None:
    """Everything drawn so far, once, for someone who just arrived or came back (nothing when the board is empty)."""
    if strokes := room.board.state():
        await ws.send_json({"type": "wb_state", "strokes": strokes})


async def _depart(admitted: Admitted, user: str) -> None:
    """A session client keeps its place for the grace period; any other leaves at once."""
    now = time.monotonic()
    if admitted.resume:
        await admitted.room.sessions.detach(user, admitted.send, now)
    else:
        await admitted.room.leave(user, now)


async def serve(hub: Hub, ws: WebSocket, who: Member) -> None:
    admitted = await admit(hub, ws, who)
    if admitted is None:
        return
    try:
        await _send_session(ws, admitted)
        await _send_audio(hub, ws, who)
        await _send_signals(ws, admitted.room)
        await _send_board(ws, admitted.room)
        await _pump(ws, admitted.room, who.user)
    except (
        WebSocketDisconnect,
        WebSocketDisconnected,
    ):  # the client left, or we closed it
        pass
    finally:
        # shield: cleanup must finish even if cancelled, or the floor could stay held
        await asyncio.shield(_depart(admitted, who.user))
