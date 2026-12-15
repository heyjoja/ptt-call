"""The store used when no data folder is configured: meetings live in memory only, as before."""

from collections.abc import Mapping

from ptt_call.floor import Event
from ptt_call.store_types import Person, Saved


class NullStore:
    def record(
        self, events: list[Event], saved: Saved, roles: Mapping[str, str]
    ) -> None:
        return None

    def set_session(self, user: str, token_hash: str) -> None:
        return None

    def user_for(self, token_hash: str) -> str | None:
        return None

    def role_of(self, user: str) -> str:
        return "participant"

    def people(self) -> tuple[Person, ...]:
        return ()

    def close(self) -> None:
        return None
