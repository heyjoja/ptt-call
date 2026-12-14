"""The audio follower used when LiveKit is not configured (ADR 0011)."""


class NullAudio:
    """Used when LiveKit is not configured: the floor works, there is just no sound."""

    async def follow(self, speaker: str | None) -> None:
        return None

    async def open_to(self, users: frozenset[str]) -> None:
        return None

    def forget(self, user: str) -> None:
        return None

    async def invoke(self, name: str, command: str) -> bool:
        return False

    async def silence(self) -> bool:
        return False

    async def agents(self) -> frozenset[str] | None:
        return frozenset()

    async def tag(self, user: str, role: str) -> None:
        return None

    async def stop_screen(self, user: str) -> bool:
        return False

    async def end(self) -> None:
        return None
