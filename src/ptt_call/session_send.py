"""What a connection is sent once, when it arrives: session, audio credentials, signal levels, the board."""

import time

from fastapi import WebSocket

from ptt_call.admission import Admitted
from ptt_call.audio_config import mint_token
from ptt_call.hub import Hub
from ptt_call.protocol import Member
from ptt_call.room import Room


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


async def _send_notes(ws: WebSocket, room: Room) -> None:
    """The notes as they are, once, for someone who just arrived or came back (nothing when none were written)."""
    if shared := room.notes.current():
        await ws.send_json({"type": "notes", **shared})


async def send_arrival(
    hub: Hub, ws: WebSocket, admitted: Admitted, who: Member
) -> None:
    await _send_session(ws, admitted)
    await _send_audio(hub, ws, who)
    await _send_signals(ws, admitted.room)
    await _send_board(ws, admitted.room)
    await _send_notes(ws, admitted.room)
