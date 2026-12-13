"""The audio follower used when LiveKit is not configured (ADR 0011)."""


class NullAudio:
    """Used when LiveKit is not configured: the floor works, there is just no sound."""

    async def follow(self, speaker: str | None) -> None:
        return None

    async def open_to(self, users: frozenset[str]) -> None:
        return None

    async def end(self) -> None:
        return None
