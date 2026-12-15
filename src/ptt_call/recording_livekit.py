"""The real recording gate: LiveKit Egress writing each microphone track to the S3 storage (ADR 0084)."""

from livekit import api

from ptt_call.audio_config import AudioConfig
from ptt_call.recording_config import RecordingConfig


class LiveKitRecordings:
    def __init__(self, audio: AudioConfig, cfg: RecordingConfig) -> None:
        self._audio, self._cfg = audio, cfg
        self._api: api.LiveKitAPI | None = None

    def _client(self) -> api.LiveKitAPI:
        if self._api is None:  # lazy: its HTTP session needs a running event loop
            self._api = api.LiveKitAPI(
                self._audio.url, self._audio.key, self._audio.secret
            )
        return self._api

    async def audio_tracks(self, room: str) -> dict[str, str]:
        try:
            listed = await self._client().room.list_participants(
                api.ListParticipantsRequest(room=room)
            )
        except api.ServerError as error:
            if error.code == "not_found":
                return {}
            raise
        return {
            t.sid: p.identity
            for p in listed.participants
            if p.kind == api.ParticipantInfo.Kind.STANDARD
            for t in p.tracks
            if t.type == api.TrackType.AUDIO and t.source == api.TrackSource.MICROPHONE
        }

    async def start(self, room: str, track_id: str) -> str:
        cfg = self._cfg
        s3 = api.S3Upload(
            access_key=cfg.access_key, secret=cfg.secret, region=cfg.region,
            endpoint=cfg.endpoint, bucket=cfg.bucket, force_path_style=True,
        )  # fmt: skip
        path = f"{room}/record/{{time}}-{{publisher_identity}}"  # inside the meeting's own folder (ADR 0086)
        file = api.DirectFileOutput(filepath=path, s3=s3)
        request = api.TrackEgressRequest(room_name=room, track_id=track_id, file=file)
        return (await self._client().egress.start_track_egress(request)).egress_id

    async def stop(self, egress_id: str) -> None:
        await self._client().egress.stop_egress(
            api.StopEgressRequest(egress_id=egress_id)
        )

    async def close(self) -> None:
        if self._api is not None:
            await self._api.aclose()

    @classmethod
    def from_env(cls, audio: AudioConfig | None) -> "LiveKitRecordings | None":
        cfg = RecordingConfig.from_env()
        return cls(audio, cfg) if audio and cfg else None
