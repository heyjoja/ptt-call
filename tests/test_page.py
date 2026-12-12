from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

from starlette.testclient import TestClient

PAGE = Path(__file__).parent.parent / "src" / "ptt_call" / "static" / "index.html"


class Tags(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.rels: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if name == "id" and value:
                self.ids.append(value)
            if tag == "link" and name == "rel" and value:
                self.rels.append(value)


def parse() -> Tags:
    tags = Tags()
    tags.feed(PAGE.read_text())
    return tags


def test_element_ids_are_unique() -> None:
    dupes = [i for i, n in Counter(parse().ids).items() if n > 1]
    assert dupes == []  # $("id") silently hits the first match, e.g. the queue button


def test_page_declares_an_icon_to_avoid_a_favicon_404() -> None:
    assert "icon" in parse().rels


def test_page_loads_its_script_as_a_module() -> None:
    assert '<script type="module" src="/static/app.js">' in PAGE.read_text()


def test_every_static_script_is_served(client: TestClient) -> None:
    scripts = sorted(
        p.relative_to(PAGE.parent).as_posix() for p in PAGE.parent.rglob("*.js")
    )
    assert "app.js" in scripts and "vendor/livekit-client.umd.js" in scripts
    for name in scripts:
        res = client.get(f"/static/{name}")
        assert res.status_code == 200 and "javascript" in res.headers["content-type"]


def test_page_loads_the_vendored_livekit_client_before_the_app() -> None:
    html = PAGE.read_text()
    lib, app = "/static/vendor/livekit-client.umd.js", "/static/app.js"
    assert lib in html and html.index(lib) < html.index(app)
