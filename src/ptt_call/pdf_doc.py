"""A small PDF writer (ADR 0086): lines of text in Helvetica, A4, new pages as needed. No package, no pictures."""

from typing import NamedTuple

WIDTH, HEIGHT, MARGIN = 595, 842, 56


class Line(NamedTuple):
    text: str
    size: int = 11
    bold: bool = False


def _escape(text: str) -> bytes:
    raw = text.encode(
        "cp1252", "replace"
    )  # Spanish and English letters; anything else becomes "?"
    return raw.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _pages(lines: list[Line]) -> list[list[tuple[Line, float]]]:
    pages: list[list[tuple[Line, float]]] = [[]]
    y: float = HEIGHT - MARGIN
    for line in lines:
        y -= line.size * 1.4
        if y < MARGIN:
            pages.append([])
            y = HEIGHT - MARGIN - line.size * 1.4
        pages[-1].append((line, y))
    return pages


def _content(page: list[tuple[Line, float]]) -> bytes:
    out = b""
    for line, y in page:
        if line.text:
            font = "F2" if line.bold else "F1"
            out += (
                b"BT /%s %d Tf %d %.1f Td (" % (font.encode(), line.size, MARGIN, y)
                + _escape(line.text)
                + b") Tj ET\n"
            )
    return out


def make_pdf(lines: list[Line]) -> bytes:
    pages = _pages(lines)
    first = 5  # objects 1-4 are the catalog, the page list and the two fonts; each page then takes two
    ids = [first + 2 * n + 1 for n in range(len(pages))]
    kids = " ".join(f"{i} 0 R" for i in ids).encode()
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [" + kids + b"] /Count %d >>" % len(pages),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
    ]
    for n, page in enumerate(pages):
        stream = _content(page)
        objs.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"endstream")
        objs.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Contents %d 0 R "
            b"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> >>"
            % (WIDTH, HEIGHT, first + 2 * n)
        )
    return _assemble(objs)


def _assemble(objs: list[bytes]) -> bytes:
    out, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    table = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objs) + 1,
        table,
    )
