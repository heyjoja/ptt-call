"""Admitting a WebSocket into a meeting: refuse it, join it, or resume it (ADR 0010, 0017)."""

import time
from typing import NamedTuple

from fastapi import WebSocket

from ptt_call.hub import Hub
from ptt_call.members import Send
from ptt_call.protocol import (
    FORBIDDEN,
    INVALID_NAME,
    NAME_TAKEN,
    NOT_FOUND,
    REPLACED,
    STALE_SESSION,
    Member,
    valid_name,
)
from ptt_call.room import Room
from ptt_call.transport import sender


class Admitted(NamedTuple):
    room: Room
    send: Send
    resume: (
        str | None
    )  # session token, when this connection can be resumed after a drop
    fresh: bool  # the token was just issued: the client must be told


def refusal(hub: Hub, who: Member) -> int | None:
    if not valid_name(who.user):
        return INVALID_NAME  # first, and with its own code, so the page can say what is wrong
    room = hub.get(who.room)
    if room is None:
        return NOT_FOUND
    if who.token and not hub.is_creator(who.room, who.token):
        return FORBIDDEN
    if who.resume and room.sessions.user_for(who.resume) != who.user:
        return STALE_SESSION  # unknown, expired, or someone else's token
    return None


async def _join(room: Room, send: Send, who: Member) -> Admitted | None:
    try:
        await room.join(who.user, send, time.monotonic())
    except ValueError:
        return None
    token = room.sessions.issue(who.user) if who.session else None
    return Admitted(room, send, token, fresh=token is not None)


async def _close_old(old: Send | None) -> None:
    close = getattr(
        old, "close", None
    )  # a live connection being replaced; a dropped one has none
    if close:
        await close(REPLACED)


async def admit(hub: Hub, ws: WebSocket, who: Member) -> Admitted | None:
    await ws.accept()
    if (code := refusal(hub, who)) is not None:
        await ws.close(code=code)
        return None
    room, send = hub.rooms[who.room], sender(ws)
    if who.resume:
        room.roles.restore(
            who.user, room.store.role_of(who.user)
        )  # their own token is the proof; before the news goes out
        await _close_old(await room.sessions.resume(who.user, send, time.monotonic()))
        admitted: Admitted | None = Admitted(room, send, who.resume, fresh=False)
    else:
        admitted = await _join(room, send, who)
    if admitted is None:
        await ws.close(code=NAME_TAKEN)
    elif who.token:  # verified by `refusal`: this is the creator
        await room.claim_main(who.user, time.monotonic())
    return admitted
