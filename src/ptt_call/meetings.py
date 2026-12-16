"""The HTTP side of meetings: create one, with the rules chosen for it (ADR 0021)."""

import time
from typing import Annotated

from fastapi import Body, FastAPI

from ptt_call.hub import Hub
from ptt_call.rules import Rules


def add_meeting_routes(app: FastAPI, hub: Hub) -> None:
    @app.post("/meetings")
    async def create_meeting(
        rules: Annotated[Rules | None, Body()] = None,
    ) -> dict[str, str]:
        rules = rules or Rules()
        code, token = hub.create(
            time.monotonic(), rules.turn_limit, rules.claim_limit, rules.about()
        )
        if rules.mode == "open":
            hub.rooms[code].start_open()
        return {"code": code, "token": token}
