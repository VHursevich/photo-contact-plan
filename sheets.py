"""Place numbered frames on paper or make a contact print from local images."""

import argparse
import csv
import sys
from decimal import InvalidOperation
from pathlib import Path

from layout import PAPER, arrange, display, mm
from proof import write_pdf


def positions(layout, count):
    paper = tuple(display(n) for n in layout.paper)
    for slot in layout.slots(count):
        yield slot.frame, slot.page, *paper, display(slot.x), display(slot.y)


def plan(count, w, h, gap):
    """Original API. All distances in millimetres."""
    yield from positions(arrange(mm(w), mm(h), mm(gap)), count)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "items", nargs="+", help="count, or ordered image paths with --pdf"
    )
    parser.add_argument("--paper", choices=PAPER, default="a4")
    parser.add_argument(
        "--orientation", choices=["auto", "portrait", "landscape"], default="auto"
    )
    parser.add_argument(
        "--center", action="store_true", help="center the grid on each page"
    )
    for option, default in [("width", 42), ("height", 32), ("gap", 4), ("margin", 10)]:
        parser.add_argument("--" + option, default=default, metavar="MM")
    parser.add_argument("--pdf", type=Path, help="write a numbered PDF instead of CSV")
    parser.add_argument(
        "--blank", action="store_true", help="draw empty frames in a PDF"
    )
    parser.add_argument(
        "--cover",
        action="store_true",
        help="crop to fill instead of fitting the whole image",
    )
    parser.add_argument("--dpi", type=int, default=240)
    a = parser.parse_args()
    try:
        layout = arrange(
            mm(a.width),
            mm(a.height),
            mm(a.gap),
            paper=a.paper,
            margin=mm(a.margin),
            orientation=a.orientation,
            center=a.center,
        )
        files = None
        if a.pdf and not a.blank:
            files = list(map(Path, a.items))
            count = len(files)
        else:
            if len(a.items) != 1 or a.cover or (a.blank and not a.pdf):
                parser.error("expected a frame count, or use --pdf with image files")
            count = int(a.items[0])
            if count < 0:
                parser.error("negative count")
        if a.pdf:
            write_pdf(a.pdf, layout, count, files=files, dpi=a.dpi, cover=a.cover)
        else:
            writer = csv.writer(sys.stdout)
            writer.writerow(["frame", "page", "page_width", "page_height", "x", "y"])
            writer.writerows(positions(layout, count))
    except (OSError, ValueError, InvalidOperation) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
