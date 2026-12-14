"""Cleaning the notes' rich text (ADR 0074). Everything that reaches a page comes through here, so a page can show it as it is.

Only plain formatting is kept: paragraphs, line breaks, bold, italic, underline, two heading sizes and lists. No tag keeps an
attribute (so no link, image, style or script can survive) and a script or style is dropped with its content.
"""

import html
from html.parser import HTMLParser

ALLOWED = {"p", "br", "strong", "em", "u", "h2", "h3", "ul", "ol", "li", "div"}
RENAMED = {"b": "strong", "i": "em", "h1": "h2", "h4": "h3", "h5": "h3", "h6": "h3"}
DROPPED = {
    "script",
    "style",
    "iframe",
    "object",
    "embed",
    "template",
    "noscript",
    "head",
    "title",
}  # with their content
MAX_DEPTH = 20  # nesting: a tower of lists would hurt everybody who opens the notes


class _Cleaner(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.open: list[str] = []
        self.skipping = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in DROPPED:
            self.skipping += 1
            return
        tag = RENAMED.get(tag, tag)
        if self.skipping or tag not in ALLOWED or len(self.open) >= MAX_DEPTH:
            return
        self.out.append(f"<{tag}>")  # the attributes are never copied
        if tag != "br":
            self.open.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in DROPPED:
            self.skipping = max(0, self.skipping - 1)
            return
        tag = RENAMED.get(tag, tag)
        if self.skipping or tag not in self.open:
            return  # an end tag with nothing open: stray
        while self.open:
            closing = self.open.pop()
            self.out.append(f"</{closing}>")
            if closing == tag:
                return

    def handle_data(self, data: str) -> None:
        if not self.skipping:
            self.out.append(html.escape(data, quote=False))


def clean(text: str) -> str:
    cleaner = _Cleaner()
    cleaner.feed(text)
    cleaner.close()
    while cleaner.open:
        cleaner.out.append(
            f"</{cleaner.open.pop()}>"
        )  # whatever was left open is closed
    return "".join(cleaner.out)
