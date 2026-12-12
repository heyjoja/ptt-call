"""The single-page demo: served at / and at the shareable meeting link (ADR 0013)."""

from pathlib import Path
from typing import Annotated

from fastapi import FastAPI
from fastapi import Path as PathParam
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ptt_call.protocol import NAME

STATIC = Path(__file__).parent / "static"
INDEX = STATIC / "index.html"


def add_pages(app: FastAPI) -> None:
    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(INDEX)

    @app.get("/m/{code}")
    async def meeting_link(
        code: Annotated[str, PathParam(pattern=NAME)],
    ) -> FileResponse:
        return FileResponse(
            INDEX
        )  # same page; the script reads the code from the address
