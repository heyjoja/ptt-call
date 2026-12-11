from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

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
