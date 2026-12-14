import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

from starlette.testclient import TestClient

from ptt_call.rules import CLAIM_RANGE, TURN_RANGE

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


def test_page_does_not_load_the_audio_library_up_front() -> None:
    """It is fetched when a meeting with audio is joined (ADR 0031), not on every visit."""
    assert (
        "livekit-client.umd" not in PAGE.read_text()
    )  # the import map names the module, it loads nothing (ADR 0076)


def test_the_stylesheets_and_fonts_the_page_uses_are_served(client: TestClient) -> None:
    sheets = re.findall(r'href="(/static/[^"]+\.css)"', PAGE.read_text())
    assert len(sheets) >= 2
    for href in sheets:
        res = client.get(href)
        assert res.status_code == 200 and "text/css" in res.headers["content-type"]
        for font in re.findall(r'url\("(/static/[^"]+\.woff2)"\)', res.text):
            assert client.get(font).status_code == 200, font


def test_the_rule_fields_start_at_60_and_7_and_their_ranges_match_the_server() -> None:
    html = PAGE.read_text()

    def field(field_id: str) -> dict[str, str]:
        tag = re.search(rf'<input id="{field_id}"[^>]*>', html)
        assert tag, field_id
        return dict(re.findall(r'(\w+)="([^"]*)"', tag.group(0)))

    turn, claim = field("new-turn"), field("new-claim")
    assert (turn["value"], claim["value"]) == (
        "60",
        "7",
    )  # always these, whatever the server's env says
    assert (int(turn["min"]), int(turn["max"])) == TURN_RANGE
    assert (int(claim["min"]), int(claim["max"])) == CLAIM_RANGE


def test_the_talk_controls_cannot_be_selected_on_ios() -> None:
    """Safari only honours the prefixed property: without it a long press selects the button text."""
    css = (PAGE.parent / "components.css").read_text()
    for selector in ("#ptt", ".controls"):
        rule = re.search(re.escape(selector) + r" \{([^}]*)\}", css)
        assert rule and "-webkit-user-select: none" in rule.group(1), selector
