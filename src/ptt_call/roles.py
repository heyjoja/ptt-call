"""Meeting roles (ADR 0010). A role belongs to a live connection and vanishes when it leaves."""

from collections.abc import Collection

from ptt_call.floor import Event


class Roles:
    def __init__(self) -> None:
        self.by_user: dict[str, str] = {}  # absent = participant

    def set_main(self, user: str) -> None:
        self.by_user[user] = "main"

    def appoint(self, actor: str, target: str, members: Collection[str]) -> list[Event]:
        if self.by_user.get(actor) != "main":
            return [("forbidden", actor)]
        if target not in members or target in self.by_user:
            return []
        self.by_user[target] = "moderator"
        return [("role", target)]

    def revoke(self, actor: str, target: str) -> list[Event]:
        if self.by_user.get(actor) != "main":
            return [("forbidden", actor)]
        if self.by_user.get(target) != "moderator":
            return []
        del self.by_user[target]
        return [("role", target)]

    def restore(self, user: str, role: str) -> None:
        """Give back a role the person proved they had (ADR 0030)."""
        if role in ("main", "moderator"):
            self.by_user[user] = role

    def is_moderator(self, user: str) -> bool:
        return user in self.by_user  # main or appointed

    def drop(self, user: str) -> None:
        self.by_user.pop(user, None)
