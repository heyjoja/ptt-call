"""Transcribe the recorded audio of one meeting and save the text next to it (ADR 0089).

Reads <code>/record/*.ogg from the S3 storage, one file per microphone track, and writes <code>/transcript.md and
<code>/transcript.json. It runs by itself when a meeting ends (see archive.py) and by hand for any meeting:
    set -a; source .env; set +a; uv run python -m ptt_call.transcribe_call <code>
"""

import asyncio
import logging
import sys

from ptt_call.openai_stt import SttConfig, transcribe
from ptt_call.recording_config import RecordingConfig
from ptt_call.s3_put import Upload, put_object
from ptt_call.s3_read import get_object, list_keys
from ptt_call.transcript import Said, as_json, markdown, merge, parse_name

log = logging.getLogger(__name__)
MAX_FILES = (
    200  # a call that made more recordings than this is cut: every file costs money
)
MIN_BYTES = 1000  # smaller than this is an empty stretch, nothing to hear
AT_ONCE = 3  # files sent to the service at the same time


async def _one(storage: RecordingConfig, stt: SttConfig, key: str) -> Said | None:
    when, person = parse_name(key) or (None, "")
    audio = await get_object(storage, key)
    if when is None or len(audio) < MIN_BYTES:
        return None
    heard = await transcribe(stt, key.rsplit("/", 1)[-1], audio)
    return Said(person, when, heard.text, heard.language) if heard.text else None


async def transcribe_call(
    code: str, storage: RecordingConfig, stt: SttConfig, header: list[str] | None = None
) -> int:
    """How many stretches of speech were written; 0 when there was nothing to transcribe."""
    keys = [k for k in await list_keys(storage, f"{code}/record/") if parse_name(k)][
        :MAX_FILES
    ]
    gate = asyncio.Semaphore(AT_ONCE)

    async def guarded(key: str) -> Said | None:
        async with gate:
            try:
                return await _one(storage, stt, key)
            except Exception as error:  # noqa: BLE001 - one bad file must not lose the others
                log.warning("could not transcribe %s: %r", key, error)
                return None

    said = merge([s for s in await asyncio.gather(*(guarded(k) for k in keys)) if s])
    if not said:
        return 0
    head = header or [f"# Transcripción — {code}"]
    await put_object(
        storage,
        Upload(
            f"{code}/transcript.md",
            markdown(head, said).encode(),
            "text/markdown; charset=utf-8",
        ),
    )
    await put_object(
        storage,
        Upload(f"{code}/transcript.json", as_json(said).encode(), "application/json"),
    )
    return len(said)


def main(args: list[str]) -> int:
    storage, stt = RecordingConfig.from_env(), SttConfig.from_env()
    if len(args) != 1 or not storage or not stt:
        print(
            "usage: python -m ptt_call.transcribe_call <code>  (needs the PTT_RECORD_S3_* settings and OPENAI_API_KEY)"
        )
        return 2
    count = asyncio.run(transcribe_call(args[0], storage, stt))
    print(
        f"{count} stretches of speech written to {args[0]}/transcript.md"
        if count
        else "nothing to transcribe"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
