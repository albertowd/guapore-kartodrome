"""The asphalt's cracks, seams and patches, and what is left of its old paint, as the real ones are: traced from the 2024
onboard lap laid flat on the road (3 cm a pixel), in metres along the lap from the start line's road and metres left of
the way the karts go. Written into the track file's marks, those there before replaced:

- MARK_CRACK_: the cracks and the open seams between the asphalt's strips, thin black lines (wide where the long seam
  is, down the north-east side), a little uneven as they are.
- MARK_PATCH_: the concrete filled into holes.
- MARK_DASH_: the white dashes left of an old line down the road's middle.
- MARK_PIT_IN_: the line that turns in to the pits before the last corners, and the word BOX beside it.

    python tools/road_marks.py

Run it again when the lap's road moves.
"""
import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACK = ROOT / "tools/reference/track.json"
LAP = ("1ROAD_NEW_1", "1ROAD_NEW_2", "1ROAD_NEW_3")
OURS = ("MARK_CRACK_", "MARK_PATCH_", "MARK_DASH_", "MARK_PIT_IN_")
STEP = 0.7  # metres between a crack's points
JITTER = 0.035  # metres a crack wanders off its line

# (lap metres, metres left): width, then each one's points
SEAM, CRACK = 0.06, 0.035
CRACKS = [
    # the way up to the east corner, and out of it
    (CRACK, [(49.9, 1.55), (51.8, 1.2), (53.4, 1.15), (54.6, 1.35), (57, 1.05), (59, 1), (62, .8), (62.7, .5)]),
    (CRACK, [(54.5, 2.7), (55.5, 2.5), (56.6, 2.2), (57.5, 2.3), (58.8, 2.1)]),
    (CRACK, [(57.95, 2.9), (57.85, 1.9)]),
    (CRACK, [(64.9, 3), (64.9, 2.2), (64.5, 1.2), (64.35, .15)]),
    (CRACK, [(64.9, 2.15), (65.8, 1.9)]),
    (CRACK, [(67.2, 1.05), (68.9, 1.1), (69.2, 1.4)]),
    (CRACK, [(68.9, 1.1), (69.05, .6)]),
    (CRACK, [(70.2, 1.7), (70.7, 1.95), (71.5, 1.8), (72.2, 1.95), (72.9, 1.6), (73.6, 1.1)]),
    (CRACK, [(73.3, 2.6), (73.1, 2.1), (72.9, 1.6), (72.5, .8), (72.4, .25)]),
    # the long seam down the north-east side
    (CRACK, [(104, -.45), (110, -.8), (115, -.65), (118, -.4), (122, -.1), (125, -.6), (130, -.75), (135, -.75),
             (145, -.5), (150, -.35)]),
    (SEAM, [(150, -.35), (156, -.2), (161, -.1), (166, .05), (181, .05), (189, .45), (193, .6), (200, .6),
            (202.5, .4)]),
    # the cracked part before the north corners
    (CRACK, [(207, 1.3), (208.6, 1.4), (210, 1.2), (212, 1.15), (215, 1.2), (216.5, 1.25), (219, 1.2), (223, 1),
             (226, .65), (227.3, .2), (228.5, -.2), (230, -.35), (232, -.6), (234, -.95), (236, -1.1)]),
    (CRACK, [(203.4, -2.4), (203.45, -1.4), (203.7, -.35), (205.7, -.45), (206.3, -.4)]),
    (CRACK, [(204.1, -2.4), (205, -1.9), (206, -1.4), (207.3, -.6), (208.6, -.1), (209.6, .4)]),
    (CRACK, [(207.4, -1.2), (208.5, -1.1), (210.2, -.7), (211.1, -.85), (213.5, -.85), (215, -.5), (217, -.4),
             (218.1, -.5)]),
    (CRACK, [(218.1, -.9), (219.5, -1.15), (220.5, -1.5), (221.2, -1.85)]),
    (CRACK, [(219.4, -.9), (220.1, -1.4)]),
    (CRACK, [(222.9, -1.7), (222.9, -2.9)]),
    (CRACK, [(228.1, 1.4), (228, .6), (227.9, -.3)]),
    (CRACK, [(231.5, .65), (231.3, .1), (231.2, -.4), (231.7, -.6)]),
    (CRACK, [(237.3, 1), (237.1, .3), (236.8, -.6), (236.7, -.9)]),
    (CRACK, [(236.8, -.6), (237.5, -.4), (238.3, -.4)]),
    (CRACK, [(238.8, .4), (238.7, -.1), (239.7, -.2), (240.6, .1), (242, .35), (243.1, .6), (243.4, .85)]),
    (CRACK, [(243.1, .6), (243.4, .3)]),
    (CRACK, [(243, -.1), (243.5, -.35), (244.3, -.15), (245.2, .05)]),
    # the joint down the middle of the way back
    (CRACK, [(243.6, -1.5), (245.5, -1.4), (247, -1.15), (250, -.6), (255, -.25), (262, -.2), (268, -.9), (275, -1),
             (285, -1.1), (290, -1), (297, -.4), (300, .15), (303, .3), (309, .4), (314, .55)]),
    (CRACK, [(284.6, -1), (284.4, -2.2)]),
    (CRACK, [(328, -.95), (332, -.85), (350, -.8), (355, -.5), (360, -.2), (375, -.2), (385, -.75), (395, -1),
             (405, -1.25), (415, -1.25), (425, -1.1), (432, -.85)]),
    (CRACK, [(470, .6), (476, .4), (485, 0), (490, -.3), (497, -.7), (505, -.8)]),
    # round the strip laid again, at the west end
    (CRACK, [(508.4, 1.6), (511, 2), (514, 1.7), (516.5, 1.2), (519, .8), (521.3, .6), (524, .5), (528.5, .6),
             (531, .7)]),
    (CRACK, [(508.5, .6), (512, 1), (514, .8), (516.5, .25), (519, -.45), (522, -.6), (524, -.9), (527, -.6),
             (530, -.4)]),
    (CRACK, [(515.8, 2.6), (516.2, 1.6)]),
    (CRACK, [(662.5, -.8), (664.7, -.8)]),
    (CRACK, [(665, -.95), (668, -.75)]),
]
# concrete in the holes: each one's outline
PATCHES = [
    [(223.3, .85), (224.3, .95), (225, .6), (225.7, .5), (226.4, .15), (226.8, -.05), (226, -.25), (225.2, -.3),
     (224.6, -.15), (224, 0), (223.7, .3), (223.4, .5)],
    [(521.4, .52), (522.3, .5), (523.1, .48), (523.1, .38), (522.2, .4), (521.4, .42)],
    [(522.4, .05), (522.6, .22), (523.1, .25), (523.3, 0), (523, -.2), (522.5, -.15)],
    [(521.3, 0), (522.2, 0), (522.2, -.12), (521.3, -.1)],
    [(529.6, .05), (530, .1), (530.2, -.1), (529.9, -.25), (529.55, -.15)],
]
# the small ones: middle, length, width
SMALL = [(233.7, -.9, 1, .16), (661.45, 1.85, 1.5, .14), (663.55, 2.65, .5, .2), (663.7, 1.45, .4, .22),
         (666.5, 1.7, .4, .25), (667.9, 1.9, .35, .25), (669, 2.1, .5, .35), (667.4, 1.45, .8, .15)]
DASHES = [(157.1, -1.55), (171.8, -.8), (186.4, -1.35), (200.9, -1.75), (218.3, -.15), (227, .1), (282.5, -.55),
          (290.5, -1.1), (305.5, 0), (313.7, -.25), (323.6, -.05), (331.4, 1.1), (346, .8), (351.9, 1.1), (357.7, 1.05),
          (591, 1.05), (597.5, 1.7), (605.8, 1.75), (613.4, .05), (645.8, -1.95), (653.5, .05), (660.8, .85),
          (668, 1.2), (677.5, -.75), (683.5, -2.4)]
DASH = (.35, .85, .07)  # the shortest, the longest, the width
PIT_IN = [(585.5, -.2), (589.7, -.1), (592.8, 0), (596.3, .3)]
BOX_AT = (585.5, -.7, -1.2, .32)  # its foot's lap metre, its left and right, its height along the road
BOX_STROKE = 0.045


class Lap:
    """The lap's middle line: a point of it at lap metres s, t metres to its left."""

    def __init__(self, track):
        self.points, self.s = [], [0.0]
        for name in LAP:
            nodes = next(r for r in track["roads"] if r["name"] == name)["curve"]
            for a, b in zip(nodes, nodes[1:], strict=False):
                p0, p3 = a["p"], b["p"]
                p1 = [p0[k] + a["out"][k] for k in (0, 1)]
                p2 = [p3[k] + b["in"][k] for k in (0, 1)]
                for i in range(80):
                    t = i / 80
                    u = 1 - t
                    self.add([u ** 3 * p0[k] + 3 * u * u * t * p1[k] + 3 * u * t * t * p2[k] + t ** 3 * p3[k]
                              for k in (0, 1)])
            self.add(nodes[-1]["p"])

    def add(self, p):
        if self.points:
            d = math.dist(self.points[-1], p)
            if d < 1e-6:
                return
            self.s.append(self.s[-1] + d)
        self.points.append(p)

    def middle(self, s):
        s = min(max(s, 0), self.s[-1])
        lo, hi = 0, len(self.s) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            lo, hi = (m, hi) if self.s[m] <= s else (lo, m)
        t = (s - self.s[lo]) / (self.s[hi] - self.s[lo])
        return [self.points[lo][k] + (self.points[hi][k] - self.points[lo][k]) * t for k in (0, 1)]

    def at(self, s, left):
        a, b = self.middle(s - 0.5), self.middle(s + 0.5)
        n = math.dist(a, b)
        along = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
        m = self.middle(s)
        return m[0] + along[1] * left, m[1] - along[0] * left  # (x west, z north: left is up cross ahead)


def mark(name, points, width, colour, smooth=False, **more):
    """A mark through the points: straight from one to the next, or smoothly."""
    n = len(points)
    closed = more.get("closed", False)

    def tangent(i):
        a = points[i - 1] if i or closed else points[0]
        b = points[(i + 1) % n] if i < n - 1 or closed else points[-1]
        return [(b[k] - a[k]) / 2 for k in (0, 1)]

    curve = []
    for i, p in enumerate(points):
        before = points[i - 1] if i or closed else p
        after = points[(i + 1) % n] if i < n - 1 or closed else p
        if smooth:
            t = tangent(i)
            into, out = [-v / 3 for v in t], [v / 3 for v in t]
            if not i and not closed:
                into = [0, 0]
            if i == n - 1 and not closed:
                out = [0, 0]
        else:
            into = [(before[k] - p[k]) / 3 for k in (0, 1)]
            out = [(after[k] - p[k]) / 3 for k in (0, 1)]
        curve.append({"p": [round(v, 3) for v in p], "in": [round(v, 3) for v in into],
                      "out": [round(v, 3) for v in out]})
    return {"name": name, "curve": curve, "width": width, "colour": colour, "style": "solid", **more}


def crack(lap, points, rnd):
    """A crack's points on the ground: every STEP along it, wandering by JITTER, its ends where they were traced."""
    out = []
    for (s0, t0), (s1, t1) in zip(points, points[1:], strict=False):
        n = max(round(math.hypot(s1 - s0, t1 - t0) / STEP), 1)
        out += [(s0 + (s1 - s0) * i / n, t0 + (t1 - t0) * i / n) for i in range(n)]
    out.append(points[-1])
    inner = range(1, len(out) - 1)
    out = [(s + rnd.uniform(-JITTER, JITTER), t + rnd.uniform(-JITTER, JITTER)) if i in inner else (s, t)
           for i, (s, t) in enumerate(out)]
    return [lap.at(*q) for q in out]


def box_word(lap):
    """BOX, read by the driver coming up to it: its letters' strokes, closed loops and lines."""
    foot, left, right, tall = BOX_AT
    wide = (left - right) / 3
    gap = 0.22 * wide

    def letter(i, strokes):
        x0 = left - i * wide
        return [[lap.at(foot + y * tall, x0 - x * (wide - gap)) for x, y in pts] for pts in strokes]

    b = [[(0, 0), (0, 1), (.8, 1), (1, .85), (1, .65), (.8, .5), (1, .38), (1, .12), (.8, 0), (0, 0)],
         [(0, .5), (.8, .5)]]
    o = [[(.25, 0), (0, .2), (0, .8), (.25, 1), (.75, 1), (1, .8), (1, .2), (.75, 0), (.25, 0)]]
    x = [[(0, 0), (1, 1)], [(1, 0), (0, 1)]]
    return letter(0, b) + letter(1, o) + letter(2, x)


def main():
    track = json.loads(TRACK.read_text(encoding="utf-8"))
    lap = Lap(track)
    rnd = random.Random(7)
    marks = [mark(f"MARK_CRACK_{i}", crack(lap, pts, rnd), width, "black", taper_start=0.4, taper_end=0.4)
             for i, (width, pts) in enumerate(CRACKS, 1)]
    outlines = [[lap.at(*q) for q in pts] for pts in PATCHES]
    for s, t, long, wide in SMALL:
        a, b = long / 2, wide / 2
        outlines.append([lap.at(s + u * a, t + v * b)
                         for u, v in ((-1, -.6), (-.7, -1), (.8, -.9), (1, .5), (.6, 1), (-.8, .9))])
    marks += [mark(f"MARK_PATCH_{i}", pts, 0.05, "concrete", smooth=True, closed=True, fill=True)
              for i, pts in enumerate(outlines, 1)]
    for i, (s, t) in enumerate(DASHES, 1):
        long = rnd.uniform(*DASH[:2])
        marks.append(mark(f"MARK_DASH_{i}", [lap.at(s - long / 2, t), lap.at(s + long / 2, t)], DASH[2], "white"))
    marks.append(mark("MARK_PIT_IN_LINE", [lap.at(*q) for q in PIT_IN], 0.1, "white", smooth=True))
    marks += [mark(f"MARK_PIT_IN_BOX_{i}", pts, BOX_STROKE, "white") for i, pts in enumerate(box_word(lap), 1)]
    objects = track["objects"]
    objects["marks"] = [m for m in objects["marks"] if not m["name"].startswith(OURS)] + marks
    TRACK.write_text(json.dumps(track, indent=1), encoding="ascii", newline="\n")
    print(f"{len(CRACKS)} cracks, {len(outlines)} patches, {len(DASHES)} dashes, the pit-in line and its word")


if __name__ == "__main__":
    main()
