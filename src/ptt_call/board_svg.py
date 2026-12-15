"""The whiteboard as one picture (ADR 0086): an SVG on white, the box around everything drawn, like the page's own PNG export."""

import math
from html import escape

from ptt_call.whiteboard import CIRCLE, LINE, RECT, TEXT, Stroke

PALETTE = (
    "#14171f",
    "#e0484f",
    "#f5a623",
    "#26a269",
    "#2f66e8",
    "#8e44ad",
    "#00a6c8",
    "#8a6d3b",
)  # as the page's
TEXT_SIZE = 6  # a text is as tall as its width setting times this
MARGIN, MIN_SIDE = 40, 200


def _radius(p: tuple[int, ...]) -> float:
    return math.hypot(p[2] - p[0], p[3] - p[1])


def _bounds(s: Stroke) -> tuple[float, float, float, float]:
    p = s.points
    if s.kind == TEXT:
        size = s.width * TEXT_SIZE
        return (
            p[0],
            p[1],
            p[0] + 0.6 * size * len(s.text),
            p[1] + size,
        )  # no font to measure with: about 0.6 em a letter
    if s.kind == CIRCLE:
        r = _radius(p)
        return p[0] - r, p[1] - r, p[0] + r, p[1] + r
    return min(p[0::2]), min(p[1::2]), max(p[0::2]), max(p[1::2])


def _shape(s: Stroke) -> str:
    p, color = s.points, PALETTE[s.color % len(PALETTE)]
    if s.kind == TEXT:
        style = f'font-size="{s.width * TEXT_SIZE}" font-weight="600" font-family="Poppins, sans-serif" dominant-baseline="hanging"'
        return f'<text x="{p[0]}" y="{p[1]}" fill="{color}" {style}>{escape(s.text)}</text>'
    line = f'stroke="{color}" stroke-width="{s.width}" stroke-linecap="round" stroke-linejoin="round"'
    if s.kind == LINE:
        return f'<line x1="{p[0]}" y1="{p[1]}" x2="{p[2]}" y2="{p[3]}" {line}/>'
    if s.kind == RECT:
        return f'<rect x="{min(p[0], p[2])}" y="{min(p[1], p[3])}" width="{abs(p[2] - p[0])}" height="{abs(p[3] - p[1])}" fill="none" {line}/>'
    if s.kind == CIRCLE:
        return (
            f'<circle cx="{p[0]}" cy="{p[1]}" r="{_radius(p):.1f}" fill="none" {line}/>'
        )
    if len(p) == 2:  # a tap is a dot
        return f'<circle cx="{p[0]}" cy="{p[1]}" r="{s.width / 2}" fill="{color}"/>'
    points = " ".join(f"{p[i]},{p[i + 1]}" for i in range(0, len(p) - 1, 2))
    return f'<polyline points="{points}" fill="none" {line}/>'


def board_svg(strokes: list[Stroke]) -> str | None:
    """None when nothing is drawn."""
    if not strokes:
        return None
    boxes = [_bounds(s) for s in strokes]
    left, top = min(b[0] for b in boxes) - MARGIN, min(b[1] for b in boxes) - MARGIN
    width = max(MIN_SIDE, max(b[2] for b in boxes) + MARGIN - left)
    height = max(MIN_SIDE, max(b[3] for b in boxes) + MARGIN - top)
    box = f"{left:.0f} {top:.0f} {width:.0f} {height:.0f}"
    body = "".join(_shape(s) for s in strokes)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}" width="{width:.0f}" height="{height:.0f}">'
        f'<rect x="{left:.0f}" y="{top:.0f}" width="{width:.0f}" height="{height:.0f}" fill="#fff"/>{body}</svg>'
    )
