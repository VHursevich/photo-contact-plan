"""Packing in exact tenths of a millimetre. Origin at the top left."""

from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal

PAPER = {
    "a4": (2100, 2970),
    "a5": (1480, 2100),
    "a3": (2970, 4200),
    "letter": (2159, 2794),
}


def mm(value):
    """Convert millimetres to integer grid units."""
    n = Decimal(str(value))
    if not n.is_finite() or not 0 <= n <= 1000 or n * 10 != int(n * 10):
        raise ValueError("use 0..1000 mm in 0.1 mm increments")
    return int(n * 10)


def display(n):
    return n // 10 if n % 10 == 0 else n / 10


@dataclass(frozen=True)
class Slot:
    frame: int
    page: int
    x: int
    y: int


@dataclass(frozen=True)
class Layout:
    paper: tuple[int, int]
    width: int
    height: int
    gap: int
    columns: int
    rows: int
    origin: tuple[int, int]

    @property
    def capacity(self):
        return self.columns * self.rows

    def slots(self, count: int) -> Iterator[Slot]:
        if count < 0:
            raise ValueError("negative frame count")
        for i in range(count):
            page, index = divmod(i, self.capacity)
            row, column = divmod(index, self.columns)
            yield Slot(
                i + 1,
                page + 1,
                self.origin[0] + column * (self.width + self.gap),
                self.origin[1] + row * (self.height + self.gap),
            )


def arrange(
    width, height, gap, *, paper="a4", margin=100, orientation="auto", center=False
):
    if min(width, height) < 1 or min(margin, gap) < 0:
        raise ValueError("invalid dimensions")
    p = PAPER[paper]
    choices = {"auto": [p, p[::-1]], "portrait": [p], "landscape": [p[::-1]]}
    candidates = []
    for page in choices[orientation]:
        columns = max(0, (page[0] - 2 * margin + gap) // (width + gap))
        rows = max(0, (page[1] - 2 * margin + gap) // (height + gap))
        if not (columns and rows):
            continue
        x = (page[0] + gap - columns * (width + gap)) // 2 if center else margin
        y = (page[1] + gap - rows * (height + gap)) // 2 if center else margin
        candidates.append(Layout(page, width, height, gap, columns, rows, (x, y)))
    if not candidates:
        raise ValueError("no slot fits inside the margins")
    return max(candidates, key=lambda c: c.capacity)
