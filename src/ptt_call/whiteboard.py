"""The strokes of one meeting's whiteboard, in order, with the limits that keep it small (ADR 0044)."""

from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from ptt_call.whiteboard_store import BoardStore

LIMIT = 100_000  # the board is an endless plane in practice: coordinates run from -LIMIT to LIMIT (ADR 0049)
COLORS = 8  # size of the palette; a colour is its index
MAX_STROKES = 5000  # live strokes on one board
MAX_NUMBERS = 400_000  # coordinates on one board: about 2 MB when sent


PEN, LINE, RECT, CIRCLE, TEXT = range(5)  # what a stroke is (ADR 0068)
MOVABLE = (
    RECT,
    CIRCLE,
    TEXT,
)  # what can be dragged: not pen strokes or straight lines (ADR 0083)
SHAPES = (
    LINE,
    RECT,
    CIRCLE,
)  # two ends, two corners, a centre and a point of the edge: four numbers
MAX_TEXT = 200


class Draft(NamedTuple):
    color: int  # index into the page's palette
    width: int  # the line's width, or a text's size
    points: tuple[
        int, ...
    ]  # x0, y0, x1, y1, ... in the 1600 x 900 board space; a text has its x, y
    kind: int = PEN
    text: str = ""  # only for kind TEXT


class Stroke(NamedTuple):
    id: int
    user: str
    color: int
    width: int
    points: tuple[int, ...]
    kind: int = PEN
    text: str = ""


class Whiteboard:
    def __init__(self, store: "BoardStore | None" = None) -> None:
        self._store = store
        self._strokes = {s.id: s for s in store.load()} if store else {}
        self._next = store.next_id() if store else 1
        self._numbers = sum(len(s.points) for s in self._strokes.values())

    def add(self, user: str, draft: Draft) -> Stroke | None:
        """The stroke as stored, or None when the board is full."""
        if (
            len(self._strokes) >= MAX_STROKES
            or self._numbers + len(draft.points) > MAX_NUMBERS
        ):
            return None
        stroke = Stroke(self._next, user, *draft)
        self._next += 1
        self._strokes[stroke.id] = stroke
        self._numbers += len(stroke.points)
        if self._store:
            self._store.save(stroke)
        return stroke

    def erase(self, stroke_id: int) -> bool:
        stroke = self._strokes.pop(stroke_id, None)
        if stroke is None:
            return False
        self._numbers -= len(stroke.points)
        if self._store:
            self._store.drop(stroke_id)
        return True

    def get(self, stroke_id: int) -> Stroke | None:
        return self._strokes.get(stroke_id)

    def move(self, stroke_id: int, dx: int, dy: int) -> Stroke | None:
        """Slide a shape or a text. The stroke as it is now, or None when it is not there, cannot be dragged, or would leave the plane."""
        stroke = self._strokes.get(stroke_id)
        if stroke is None or stroke.kind not in MOVABLE:
            return None
        points = tuple(p + (dy if i % 2 else dx) for i, p in enumerate(stroke.points))
        if any(abs(p) > LIMIT for p in points):
            return None
        moved = stroke._replace(points=points)
        self._strokes[stroke_id] = moved  # same place in the order: it keeps its layer
        if self._store:
            self._store.move(stroke_id, points)
        return moved

    def undo(self, user: str) -> int | None:
        """Erase the last stroke this person drew; its id, or None when they have none."""
        mine = [s.id for s in self._strokes.values() if s.user == user]
        return mine[-1] if mine and self.erase(mine[-1]) else None

    def state(self) -> list[Stroke]:
        return list(self._strokes.values())

    def close(self) -> None:
        if self._store:
            self._store.close()
