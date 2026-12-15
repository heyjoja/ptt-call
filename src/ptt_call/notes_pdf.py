"""The meeting notes as a PDF (ADR 0086): headings, paragraphs and lists; bold and italic inside a line are not kept."""

import textwrap
from html.parser import HTMLParser

from ptt_call.ficha import CallFacts, ficha
from ptt_call.pdf_doc import Line, make_pdf

SIZES = {"h2": 18, "h3": 14}  # everything else is 11
CHAR = 0.55  # about how wide a letter is, in ems, to know where to break a line
USABLE = 483  # points of A4 between the margins


class _Notes(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[Line] = []
        self._text, self._block = "", "p"
        self._lists: list[
            list[int]
        ] = []  # one counter per open list; 0 marks a bullet list

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("ul", "ol"):
            self._lists.append([0 if tag == "ul" else 1])
        elif tag in ("p", "div", "h2", "h3", "li"):
            self.flush()
            self._block = tag
        elif tag == "br":
            self.flush()

    def handle_endtag(self, tag: str) -> None:
        if tag in ("p", "div", "h2", "h3", "li"):
            self.flush()
            self._block = "p"
        elif tag in ("ul", "ol") and self._lists:
            self._lists.pop()

    def handle_data(self, data: str) -> None:
        self._text += data

    def flush(self) -> None:
        text = " ".join(self._text.split())
        self._text = ""
        if not text:
            return
        size, bold = SIZES.get(self._block, 11), self._block in SIZES
        prefix = self._bullet() if self._block == "li" and self._lists else ""
        width = max(10, int(USABLE / (size * CHAR)) - len(prefix))
        for i, part in enumerate(textwrap.wrap(text, width)):
            self.lines.append(
                Line((prefix if i == 0 else " " * len(prefix)) + part, size, bold)
            )
        self.lines.append(Line("", 6))

    def _bullet(self) -> str:
        counter = self._lists[-1]
        if counter[0] == 0:
            return "•  "
        counter[0] += 1
        return f"{counter[0] - 1}.  "


def notes_pdf(html: str, facts: CallFacts) -> bytes | None:
    """The fact sheet and then the notes. None when nobody came and nothing was written."""
    parser = _Notes()
    parser.feed(html)
    parser.close()
    parser.flush()
    if not parser.lines and not facts.people:
        return None
    return make_pdf(
        [*ficha(facts), *(parser.lines or [Line("No se escribieron notas.")])]
    )
