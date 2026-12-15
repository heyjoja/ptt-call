"""When a meeting ends, its pictures, whiteboard and notes go to the S3 storage, in the meeting's own folder (ADR 0086, 0087).

<meeting code>/<snapshot>.jpg ..., <meeting code>/whiteboard.svg, <meeting code>/notes.pdf (the call's fact sheet and then
the notes). The recordings are already in <meeting code>/record/ (ADR 0084). Best effort: a failed upload is logged and
never touches the meeting. Once everything is safe in the storage the meeting's local folder is forgotten.
"""

import asyncio
import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, NamedTuple

from ptt_call.board_svg import board_svg
from ptt_call.ficha import CallFacts, header
from ptt_call.notes_pdf import notes_pdf
from ptt_call.openai_stt import SttConfig
from ptt_call.recording_config import RecordingConfig
from ptt_call.s3_put import Upload, put_object
from ptt_call.transcribe_call import transcribe_call

if TYPE_CHECKING:
    from ptt_call.room import Room

log = logging.getLogger(__name__)
SETTLE = 10.0  # seconds to let LiveKit finish writing the audio of a call that has just ended


class Keep(NamedTuple):
    code: str
    uploads: list[Upload]
    header: list[str]  # the top of transcript.md


def facts(code: str, room: "Room", now: float) -> CallFacts:
    """The call lasted from its start until the last person left (or until now, if somebody is still there)."""
    ended = room.idle_since if room.idle_since is not None else now
    seconds = max(0.0, ended - room.started)
    finish = datetime.now().astimezone() - timedelta(seconds=max(0.0, now - ended))
    return CallFacts(
        code,
        room.about,
        finish - timedelta(seconds=seconds),
        seconds,
        room.store.people(),
    )


def collect(code: str, room: "Room", now: float) -> list[Upload]:
    """What there is to keep: nothing is uploaded for a thing that was never made."""
    out = [
        Upload(f"{code}/{path.name}", path.read_bytes(), "image/jpeg")
        for path in room.snapshots.files()
    ]
    if svg := board_svg(room.board.state()):
        out.append(Upload(f"{code}/whiteboard.svg", svg.encode(), "image/svg+xml"))
    notes = room.notes.current()
    if pdf := notes_pdf(str(notes["html"]) if notes else "", facts(code, room, now)):
        out.append(Upload(f"{code}/notes.pdf", pdf, "application/pdf"))
    return out


def prepare(code: str, room: "Room", now: float) -> Keep:
    return Keep(code, collect(code, room, now), header(facts(code, room, now)))


class Archive:
    def __init__(self, cfg: RecordingConfig, stt: SttConfig | None = None) -> None:
        self._cfg, self._stt = (
            cfg,
            stt,
        )  # no speech-to-text key: the audio is only kept, not transcribed (ADR 0089)
        self._tasks: set[asyncio.Task[None]] = (
            set()
        )  # kept so a running upload is not garbage collected

    @classmethod
    def from_env(cls) -> "Archive | None":
        cfg = RecordingConfig.from_env()
        return cfg and cls(cfg, SttConfig.from_env())

    def keep(self, kept: Keep, done: Callable[[], None]) -> None:
        """Send in the background (the room is closed right after this); `done` runs only if every upload worked."""
        task = asyncio.create_task(self._send(kept, done))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _send(self, kept: Keep, done: Callable[[], None]) -> None:
        uploads = kept.uploads
        results = await asyncio.gather(
            *(put_object(self._cfg, u) for u in uploads), return_exceptions=True
        )
        failed = [
            (u, r)
            for u, r in zip(uploads, results, strict=True)
            if isinstance(r, BaseException)
        ]
        for upload, error in failed:
            log.warning(
                "could not save %s of meeting %s: %r", upload.key, kept.code, error
            )
        if not failed:
            await asyncio.to_thread(done)
        await self._transcribe(kept)

    async def _transcribe(self, kept: Keep) -> None:
        """After the files are kept: the recorded audio becomes <code>/transcript.md. Never touches the meeting."""
        if self._stt is None:
            return
        await asyncio.sleep(SETTLE)
        try:
            await transcribe_call(kept.code, self._cfg, self._stt, kept.header)
        except Exception as error:  # noqa: BLE001 - it can be run again by hand from the stored audio
            log.warning("could not transcribe meeting %s: %r", kept.code, error)
