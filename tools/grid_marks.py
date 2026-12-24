"""The grid's boxes painted on the road, as the real ones are (the onboard videos): before each slot a white bar
across, two short legs back from its ends, and the slot's number just ahead of it; and a yellow line across the road,
from side to side, between the sixth row and the seventh. Written into the track file's marks (MARK_GRID_, MARK_GRID_NO_
and MARK_GRID_YELLOW, those there before replaced) from the layout's grid as it is placed: run it again whenever the
grid moves.

    python tools/grid_marks.py [layout]
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACK = ROOT / "tools/reference/track.json"
AHEAD = 1.1  # metres the bar is ahead of the slot's middle (just past a kart's nose)
WIDE = 1.45  # the bar's length across
LEG = 0.5  # the legs' length back
NUMBER_AHEAD = 0.4  # metres the number's middle is ahead of the bar
NUMBER_SIZE = 0.5
YELLOW_AFTER_ROW = 6  # the yellow line across is behind this row of two
YELLOW_BACK = 1.6  # metres behind that row's bars
LINE = 0.12


def line(name, a, b, **more):
    d = [(b[0] - a[0]) / 3, (b[1] - a[1]) / 3]
    r = lambda v: round(v, 3)  # noqa: E731
    return {"name": name, "curve": [{"p": [r(a[0]), r(a[1])], "in": [0.0, 0.0], "out": [r(d[0]), r(d[1])]},
                                    {"p": [r(b[0]), r(b[1])], "in": [r(-d[0]), r(-d[1])], "out": [0.0, 0.0]}],
            "width": LINE, "colour": "white", "style": "solid", **more}


def slot_point(g, ahead, left_of):
    """A point of a slot: metres ahead of its middle and to its left (x west, y up, z north: left is up cross ahead)."""
    f = (math.sin(g["heading"]), math.cos(g["heading"]))  # ahead, from +z toward +x
    return g["x"] + f[0] * ahead + f[1] * left_of, g["z"] + f[1] * ahead - f[0] * left_of


def road_edges(track, q, left):
    """How far the road reaches from point q to its left and to its right, along the direction left: from the
    nearest point of the roads' middle lines and the road's widths there."""
    best = None
    for road in track["roads"]:
        nodes = road["curve"]
        for a, b in zip(nodes, nodes[1:], strict=False):
            p0, p3 = a["p"], b["p"]
            p1 = [p0[0] + a["out"][0], p0[1] + a["out"][1]]
            p2 = [p3[0] + b["in"][0], p3[1] + b["in"][1]]
            for i in range(41):
                t = i / 40
                c = [(1 - t) ** 3 * p0[k] + 3 * (1 - t) ** 2 * t * p1[k] + 3 * (1 - t) * t * t * p2[k] + t ** 3 * p3[k]
                     for k in (0, 1)]
                d = math.dist(c, q)
                if best is None or d < best[0]:
                    w = [a[s] + (b[s] - a[s]) * t for s in ("left", "right")]
                    best = (d, c, w)
    _, c, (wl, wr) = best
    off = (q[0] - c[0]) * left[0] + (q[1] - c[1]) * left[1]
    return wl - off, wr + off


def main():
    layout = sys.argv[1] if len(sys.argv) > 1 else "guapore"
    raw = TRACK.read_bytes()
    track = json.loads(raw.decode("utf-8"))
    objects = track["objects"]
    grid = objects["layouts"][layout]["grid"]
    marks = [m for m in objects["marks"] if not m["name"].startswith("MARK_GRID_")]
    bars, numbers = [], []
    for n, g in enumerate(grid, 1):
        def at(a, c, g=g):
            return slot_point(g, a, c)

        lft, rgt = at(AHEAD, WIDE / 2), at(AHEAD, -WIDE / 2)
        bars.append(line("", lft, rgt))
        bars.append(line("", lft, at(AHEAD - LEG, WIDE / 2)))
        bars.append(line("", rgt, at(AHEAD - LEG, -WIDE / 2)))
        # the number's line runs from the driver's left to right, so it reads upright coming up to it
        numbers.append(line(f"MARK_GRID_NO_{n}", at(AHEAD + NUMBER_AHEAD, 0.165), at(AHEAD + NUMBER_AHEAD, -0.165),
                            number=n, size=NUMBER_SIZE))
    pair = grid[2 * YELLOW_AFTER_ROW - 2:2 * YELLOW_AFTER_ROW]
    row = {k: (pair[0][k] + pair[1][k]) / 2 for k in ("x", "z", "heading")}
    q = slot_point(row, AHEAD - YELLOW_BACK, 0)
    f = (math.sin(row["heading"]), math.cos(row["heading"]))
    reach_l, reach_r = road_edges(track, q, (f[1], -f[0]))
    yellow = line("MARK_GRID_YELLOW", slot_point(row, AHEAD - YELLOW_BACK, reach_l - 0.15),
                  slot_point(row, AHEAD - YELLOW_BACK, -(reach_r - 0.15)))
    yellow.update(colour="yellow", width=0.12)
    for i, b in enumerate(bars, 1):
        b["name"] = f"MARK_GRID_{i}"
    objects["marks"] = marks + bars + numbers + [yellow]
    crlf = b"\r\n" in raw
    out = json.dumps(track, indent=1)
    TRACK.write_bytes((out.replace("\n", "\r\n") if crlf else out).encode("utf-8"))
    print(f"{len(grid)} boxes painted: {len(bars)} lines and {len(numbers)} numbers; the yellow line across, "
          f"{reach_l + reach_r - 0.3:.1f} m")


if __name__ == "__main__":
    main()
