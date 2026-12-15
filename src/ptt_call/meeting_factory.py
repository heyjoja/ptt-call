"""Building a Room the way the hub wants it, for a new meeting and for one brought back from disk (ADR 0030)."""

from typing import TYPE_CHECKING

from ptt_call.audio_gate import RoomAudio
from ptt_call.polls import Polls
from ptt_call.room import Room
from ptt_call.snapshots import Snapshots
from ptt_call.store_types import Limits
from ptt_call.whiteboard import Whiteboard
from ptt_call.whiteboard_store import BoardStore

if TYPE_CHECKING:
    from ptt_call.hub import Hub


def build_room(hub: "Hub", code: str, limits: Limits) -> Room:
    room = Room(limits.turn, limits.claim, hub.beat_limit)
    room.grace = hub.grace
    room.signals.beat = hub.signal_every
    room.polls = Polls(salt=code)
    if hub.data_dir:
        room.board = Whiteboard(BoardStore.at(hub.data_dir, code))
        room.snapshots = Snapshots(hub.data_dir / code / "snapshots")
    if hub.audio and hub.audio.cfg.agent:
        room.reserved = (
            hub.audio.cfg.agent,
        )  # listed only once it is really there (ADR 0054)
    if hub.audio:
        room.audio = RoomAudio(hub.audio.gate, code)
    room.recorder.use(hub.recordings, code)
    return room
