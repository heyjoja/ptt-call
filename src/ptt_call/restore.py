"""Bringing a meeting back from its folder (ADR 0030).

Everyone who was in it starts as "reconnecting": their name stays taken and their role and raised hand wait
for them for the grace period, exactly as after a dropped connection (ADR 0017). Nobody is trusted because
a file says so: roles are given back only when the person shows their session token or the creator token.
"""

import time
from typing import TYPE_CHECKING

from ptt_call.meeting_factory import build_room
from ptt_call.notes import Notes
from ptt_call.polls import Polls
from ptt_call.room import Room
from ptt_call.store import MeetingStore

if TYPE_CHECKING:
    from ptt_call.hub import Hub


def restore_room(hub: "Hub", code: str) -> Room | None:
    store = MeetingStore.open(hub.data_dir, code) if hub.data_dir else None
    if store is None:
        return None
    data = store.load()
    if data.saved.ended:
        store.close()
        return None
    room, now = build_room(hub, code, data.limits), time.monotonic()
    room.store, room.duplex = store, data.saved.duplex
    room.about = data.about
    room.polls = Polls(
        store.poll_store(), salt=code
    )  # the poll that was on comes back with its counts
    room.notes = Notes(store.notes_store())  # and the notes as they were
    room.board_on = (
        data.saved.board
    )  # shown again only if it was on when the meeting stopped (ADR 0047)
    room.sessions.adopt(data.people, now)
    room.hands.order = [user for user in data.saved.hands if user in room.members]
    room.idle_since = None if room.members else now
    room.started = now - max(
        0.0, data.age
    )  # the call began when the meeting was created, not when it came back
    hub.rooms[code], hub.creators[code] = room, data.creator_hash
    return room
