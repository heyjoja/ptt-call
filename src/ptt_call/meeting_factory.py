"""Building a Room the way the hub wants it, for a new meeting and for one brought back from disk (ADR 0030)."""

from typing import TYPE_CHECKING

from ptt_call.audio_gate import RoomAudio
from ptt_call.room import Room
from ptt_call.store_types import Limits

if TYPE_CHECKING:
    from ptt_call.hub import Hub


def build_room(hub: "Hub", code: str, limits: Limits) -> Room:
    room = Room(limits.turn, limits.claim, hub.beat_limit)
    room.grace = hub.grace
    room.signals.beat = hub.signal_every
    if hub.audio:
        room.audio = RoomAudio(hub.audio.gate, code)
    return room
