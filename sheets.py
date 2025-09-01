import argparse, csv, sys


def plan(count, w, h, gap):
    if count < 0 or min(w, h) < 1 or gap < 0:
        raise ValueError("invalid dimensions")

    def capacity(paper):
        return tuple((d - 20 + gap) // (s + gap) for d, s in zip(paper, (w, h)))

    options = [(210, 297), (297, 210)]
    paper = max(options, key=lambda p: capacity(p)[0] * capacity(p)[1])
    cols, rows = capacity(paper)
    if not cols * rows:
        raise ValueError("no slot fits")
    for i in range(count):
        page, slot = divmod(i, cols * rows)
        y, x = divmod(slot, cols)
        yield i + 1, page + 1, *paper, 10 + x * (w + gap), 10 + y * (h + gap)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("count", type=int)
    for k, v in [("width", 42), ("height", 32), ("gap", 4)]:
        p.add_argument("--" + k, type=int, default=v)
    a = p.parse_args()
    out = csv.writer(sys.stdout)
    try:
        rows = plan(a.count, a.width, a.height, a.gap)
        first = next(rows, None)
        out.writerow(["frame", "page", "page_width", "page_height", "x", "y"])
        if first:
            out.writerow(first)
        out.writerows(rows)
    except ValueError as e:
        p.error(str(e))
