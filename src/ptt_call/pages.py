"""The page, its files and the service worker, tuned for slow links (ADR 0013, 0031)."""

import os
from pathlib import Path
from typing import Annotated, Any

from fastapi import FastAPI
from fastapi import Path as PathParam
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.gzip import GZipMiddleware

from ptt_call.protocol import NAME
from ptt_call.shell import STATIC, call_files, modules, render_worker

INDEX = STATIC / "index.html"
KEPT = {
    "vendor",
    "sound",
}  # never edited in place: a day is safe; the app's own files are checked every time
KEEP_A_DAY = "public, max-age=86400"


class Assets(StaticFiles):
    def file_response(self, full_path: Any, *args: Any, **kwargs: Any) -> Response:
        response = super().file_response(full_path, *args, **kwargs)
        kept = Path(full_path).relative_to(STATIC).parts[0] in KEPT
        response.headers["Cache-Control"] = KEEP_A_DAY if kept else "no-cache"
        return response


def render_index() -> str:
    """The page with every module preloaded: the browser fetches them side by side instead of one level at a time."""
    links = "".join(f'<link rel="modulepreload" href="{url}">\n' for url in modules())
    on = (
        os.environ.get("PTT_LOADING_ANIMATION", "1") != "0"
    )  # the entering screen can be switched off
    meta = f'<meta name="ptt-loading" content="{"on" if on else "off"}">\n'
    return INDEX.read_text().replace("</head>", meta + links + "</head>", 1)


FRESH = {"Cache-Control": "no-cache"}


def add_pages(app: FastAPI) -> None:
    app.add_middleware(GZipMiddleware, minimum_size=500)
    app.mount("/static", Assets(directory=STATIC), name="static")

    @app.get("/")
    async def index() -> HTMLResponse:
        return HTMLResponse(render_index(), headers=FRESH)

    @app.get("/m/{code}")
    async def meeting_link(
        code: Annotated[str, PathParam(pattern=NAME)],
    ) -> HTMLResponse:
        return HTMLResponse(
            render_index(), headers=FRESH
        )  # the script reads the code from the address

    add_support_files(app)


def add_support_files(app: FastAPI) -> None:
    """What the page asks for besides itself: the slow-link manifest and the service worker (ADR 0031)."""

    @app.get("/preload.json")
    async def preload() -> JSONResponse:
        return JSONResponse(call_files(), headers=FRESH)

    @app.get("/sw.js")
    async def worker() -> Response:
        return Response(render_worker(), media_type="text/javascript", headers=FRESH)
