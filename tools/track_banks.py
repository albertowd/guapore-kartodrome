"""The lap's road at its measured heights, and the ground beside it: terrain/track_banks.npz, a raster edit (the last but
tools/dirt_road.py's, which is made from this one's ground: run it again after this).

Google's heights (about 10 m apart) miss most of the track's rises and falls. They were measured instead from the videos
(terrain/road_profile.json): two laps of the 2024 onboard (wk0CQbLpx74), a frame every 2 m, and the 2017 video from the
race control (pL8itrblrVY), fitted together: the road's edges as track.json has them, the scenery seen from frame to
frame, and the tips of the hairpins as seen from the race control. The fit's slow drift was then taken out by giving
every wall, board and roof seen from two parts of the lap one height (they agree within about 0.15 m). One stretch is not
as measured: from the first corner's way out to the east corner's (30 to 160 m) the fit had the road 1.2 m up to the east
corner's way in; the 2017 video has the dirt road and the wall beside it level there, and the user knows the track as only
going down from the pits to the east corner, so the profile is level to the corner's middle, then down. The profile has
the road's middle and its camber (degrees, + lower on its left) by lap metres. The large slope of the whole ground is
Google's. The profile is the measured one smoothed, for a kart to ride without bumps.

- The lap's road is set to the profile, about the middle of the lap's roads (track.json's, not the racing line).
- Each road's own plane carries on COLLAR_M past its edge, then eases into the ground beside it. The build reads this
  edit linearly between its cells, half a metre apart: a cell beside the road at another height (a bank, a tyre wall's
  ground) leaked into the road's outermost row wherever the edge crossed a row of cells, a small spike in the white
  line every metre or two.
- The pit lane and its apron have a profile of their own along the lane's middle, as even as it can be: on the lap's road
  where it leaves and joins it, a little under it beside the west straight (PIT_LOW_M), level with it through the pit hall,
  and from the hall down to the pit exit at the heights of PIT_EXIT: about -1.1 m there, as the 2024 onboard has it (its
  edges read in the frames at 0:53.2 and 0:53.5, the camera fitted to the kerb and the straight's edges, to about 0.1 m)
  and as the feet of the tyre walls either side of it were measured (-1.0 and -1.17 m).
- The ground beside it takes the road's change, spread as a smooth sheet (Laplace's equation between the roads, nothing
  FADE_M out): between two roads at different heights an even slope of grass, not a bank made for it. The stone wall, its
  made ground and the tyre walls go with it.
- The ground under the tyre walls is level with the edge of the road beside them, as measured all along them in the 2024
  onboard (the line where the grass meets the tyres), under every row of a wall alike; where it is not, TYRES_OFF has
  the difference, and TYRE_GROUND the height of the inner wall's end. Each wall is one curve in the editor, of several
  colours and heights, so the tables go by places along the walls (from one point to another, the wall's points nearest
  them), not by their names: a wall renamed or its nodes moved a little keeps its own, and one moved far from its
  points is told of when this runs. A wall with no room for a bank between it and the
  road (its nearest stacks' feet inside the road's collar) has none of its difference, less of it the less room there
  is: its stacks stood half in the bank, one side in the air. The wall between the west straight and the pit lane
  (TYRES_BY_LAP) keeps to the lap's road all along it: the pit lane is as near and up to 0.5 m lower, and taking
  whichever was nearer had it up and down. The wall along the island between the start straight and the pit exit lane
  (TYRES_BETWEEN) stands on the even slope from one road's edge to the other's: a difference of its own under the nearer
  road put it in a ditch between two banks.
- The infield round the big tree (PLATEAU): one level ground at the tree bed's top, cut down to the roads round it by
  grass slopes (the 2013 and 2024 videos; the user's account). The bed, its wall and the ground before it go up or down
  as one piece.
- The yard behind the stone wall (CAP): no higher than the stone wall's top at the track's high part, the top of the east
  corner (the user's account).

The ground before is read from the built track without this edit (give it and dirt_road.npz "off": true in terrain.json
and build before running it again), each cell's height from the floor's own triangle there, with the AI line from the
same build. That build has no roughness either (the objects' "surface" in track.json, put back after): it is built into the
floor, and would be read as the ground's own:

    python tools/track_banks.py <track.kn5> [<fast_lane.ai>]
"""

import json
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline, LinearNDInterpolator, griddata
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
from shapely import Polygon, contains_xy

sys.path.insert(0, str(Path(__file__).parent))
import kn5io  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TRACK = ROOT / "tools" / "reference" / "track.json"
PROFILE = ROOT / "tools" / "reference" / "terrain" / "road_profile.json"
BED = ROOT / "tools" / "reference" / "terrain" / "tree_bed_top.json"
OUT = ROOT / "tools" / "reference" / "terrain" / "track_banks.npz"
AREA = (-170.0, 130.0, -100.0, 135.0)  # x0, x1, z0, z1
CELL = 0.5
LAP = 749.35

LAP_ROADS = ("1ROAD_NEW_1", "1ROAD_NEW_2", "1ROAD_NEW_3")  # the lap's roads, in its order (the others follow them)
VERGE_M = 0.5  # the plateau's slopes: level with the road's edge this far out
SLOPE = 0.25  # their rise a metre out
BANK_MIN_M = 1.5  # no narrower
FADE_M = 20.0  # the road's change spread over the ground beside it, to nothing this far out
ROAD_M = 0.35  # a cell this near a road's point is under the road
COLLAR_M = 0.85  # a road's own plane carried on this far from its points: every cell the build reads for a point of it
COLLAR_EASE_M = 0.75  # then eased into the ground beside it over this
COLLAR_SWITCH_M = 0.5  # between the lap's road and the pit lane: from one's plane to the other's over this

# the tyre walls (every curve of tyre stacks) stand level with the road's edge; but along these parts of them, each from one
# point to another (x, z: the wall's points nearest them, no farther than TYRES_AT_M), so much over it (m)
TYRES_OFF = [
    # (the north-east wall, from its start by the pit exit, and its end)
    ((-37.207, 15.597), (-40.81, 19.03), -0.15),
    ((-40.81, 19.03), (-44.83, 22.01), -0.23),
    ((-44.83, 22.01), (-51.744, 25.405), -0.3),
    ((-51.744, 25.405), (-70.014, 33.69), -0.15),
    ((-17.43, 93.27), (13.507, 73.505), 0.1),
    ((13.507, 73.505), (14.435, 60.455), 0.25),
    # (the west wall, on to the pit entry; its end on the apron, level with it)
    ((70.617, 43.419), (74.274, 40.956), -0.15),
    ((74.274, 40.956), (76.897, 39.211), -0.3),
    ((76.897, 39.211), (79.995, 37.047), -0.4),
    ((79.995, 37.047), (85.367, 32.675), -0.5),
    ((85.367, 32.675), (89.491, 27.893), -0.65),
    ((89.491, 27.893), (103.478, 1.508), -0.35),
    ((103.478, 1.508), (99.233, -24.479), -0.25),
    ((99.233, -24.479), (98.381, -27.511), -0.12),
    # (the hairpin's, the chicane's)
    ((68.097, 22.45), (72.721, 16.505), -0.25),
    ((-16.907, 51.413), (-8.612, 44.397), -0.1),
]
# this part keeps to the lap's road's edge, though another road (the pit lane) is as near: the wall between the west
# straight and the pit lane
TYRES_BY_LAP = [((96.882, 2.895), (71.988, -44.305))]
# this part stands on the even slope between the lap's road and the pit lane, each edge's height by how near it is: the
# wall along the middle of the island between the start straight and the pit exit lane
TYRES_BETWEEN = [((-2.841, -4.887), (-28.725, 20.031))]
TYRES_AT_M = 1.5  # a wall's point no farther than this from a table's is the one it means
TYRES_REACH_M = 7.5  # no farther from a road than this
TYRES_HALF_M = 0.8  # the ground this far each side of each row of them too
TYRES_SPACING_M = 0.62  # between a wall's rows (the editor's, unless the wall says), each further to its right
TYRES_FOOT_M = 0.45  # a stack's foot and a little round it, from its row's line
# the inner wall's end, out on the grass and under the road (TYRES_ALONE: that part of it, not by the road's edge):
# (x, z, the ground's height there) along it
TYRES_ALONE = [((-14.979, 32.237), (-38.335, 43.752))]
TYRE_GROUND = [
    [(-38.0, 43.8, -0.84), (-33.3, 43.6, -0.98), (-29.8, 42.4, -1.07), (-26.9, 40.8, -1.2), (-23.8, 38.9, -1.3),
     (-21.1, 37.0, -1.3), (-18.2, 34.8, -1.34), (-15.0, 32.2, -1.42)],
]  # fmt: skip
# the pit lane: under the lap's road beside it by so much between these lap metres; in the hall between these corners (x, z)
# level with the lap's nearer edge; how stiff its profile is (the larger the smoother); over the lap's road this far from it
PIT_LANE, PIT_APRON = "1ROAD_NEW_4", "1ROAD_AREA_1"
PIT_LOW_M, PIT_LOW_LAP = 0.3, (600.0, 625.0)
PIT_HALL = [(60.0, -60.0), (66.0, -50.0), (-5.0, -5.0), (-16.0, -8.0), (-10.0, -20.0)]
# past the hall, down to the pit exit: the lane's height (x, z, m) at these points along it, evenly between them
PIT_EXIT = [(-21.5, 3.3, -1.0), (-27.1, 11.6, -1.1), (-34.4, 21.1, -1.1), (-39.0, 24.8, -1.04)]
PIT_STIFF = 4000.0
PIT_MEETS_M = 5.0

# the infield round the big tree: its corners (x, z), its level a little under the bed's top, eased out past its sides
PLATEAU = [(87.5, -27.0), (87.5, 6.0), (80.0, 13.0), (69.0, 13.0), (64.0, 2.0), (57.0, -4.0), (46.0, -8.0), (40.0, -16.0),
           (60.0, -30.0), (78.0, -30.0)]  # fmt: skip
PLATEAU_UNDER_M = 0.02  # under the bed's top
PLATEAU_EASE_M = 6.0
BED_CLEAR_M = 0.3  # the bed's disc and this round it left alone
WALL_FRONT_M = 3.0  # in front of the bed's wall, left as tools/tree_bed.py made it for this
WALL_END_DEG = 15.0  # eased back to the plateau past its ends over this

# the yard behind the stone wall no higher than the top of the east corner and this: about the wall's top
CAP_OVER_M = 0.95
CAP_FROM_M, CAP_EASE_M = 8.5, 6.0  # behind the wall from past the made ground's held top, eased in
# the yard: from the wall's ends round the sand field and the dirt road behind it (x, z), eased out past its sides
YARD = [(-18.0, -14.0), (-64.0, 100.0), (-100.0, 108.0), (-128.0, 80.0), (-135.0, 35.0), (-110.0, 15.0), (-70.0, -8.0),
        (-30.0, -22.0)]  # fmt: skip
YARD_EASE_M = 15.0
WALL = "STONE_WALL"


def ease(t):
    t = np.clip(t, 0, 1)
    return 0.5 - 0.5 * np.cos(np.pi * t)


def profile():
    """The road's height and camber, as functions of lap metres."""
    q = json.loads(PROFILE.read_text(encoding="utf-8"))
    at = np.r_[q["s"], LAP]
    y, c = np.r_[q["height"], q["height"][0]], np.r_[q["camber"], q["camber"][0]]
    return (CubicSpline(at, v, bc_type="periodic") for v in (y, c))


def lap_line(path):
    b = Path(path).read_bytes()
    n = struct.unpack_from("<4i", b, 0)[1]
    p = np.frombuffer(
        b, dtype=np.dtype([("x", "<f4"), ("y", "<f4"), ("z", "<f4"), ("s", "<f4"), ("i", "<i4")]), count=n, offset=16
    )
    return np.c_[p["x"], p["y"], p["z"], p["s"]].astype(float)


def wall_points(o, step=0.25):
    pts = []
    for a, b in zip(o["curve"], o["curve"][1:], strict=False):
        p0, p1 = np.array(a["p"], float), np.array(b["p"], float)
        c0, c1 = p0 + np.array(a.get("out", [0, 0]), float), p1 + np.array(b.get("in", [0, 0]), float)
        t = np.linspace(0, 1, 2000)[:, None]
        pts.append(((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c0 + 3 * (1 - t) * t**2 * c1 + t**3 * p1)[:-1])
    pts.append(np.array([o["curve"][-1]["p"]], float))
    P = np.concatenate(pts)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    at = np.linspace(0, s[-1], max(int(s[-1] / step), 1) + 1)
    return np.c_[np.interp(at, s, P[:, 0]), np.interp(at, s, P[:, 1])]


def lap_metres(L, M):
    """The lap metres (the AI line's, L) of the points of the road's middle M, running on evenly from each to the next."""
    i = cKDTree(L[:, [0, 2]]).query(M)[1]
    d = np.roll(L, -1, axis=0)[i][:, [0, 2]] - np.roll(L, 1, axis=0)[i][:, [0, 2]]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    s = np.unwrap(L[i, 3] + np.einsum("ij,ij->i", M - L[i][:, [0, 2]], d), period=LAP)
    even = np.arange(len(M)) * LAP / len(M)
    return (gaussian_filter1d(s - even, 8, mode="wrap") + even) % LAP


def sections(C, Q):
    """The road's middle nearest each of Q: its lap metres, height, and Q's offset from it (+ to the left)."""
    i = cKDTree(C[:, [0, 2]]).query(Q)[1]
    j = (i + 1) % len(C)
    k = (i - 1) % len(C)
    d = C[j][:, [0, 2]] - C[k][:, [0, 2]]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    left = np.c_[d[:, 1], -d[:, 0]]  # x west, z north: the left of the way the lap goes
    off = np.einsum("ij,ij->i", Q - C[i][:, [0, 2]], left)
    # (between the middle's points too: lap metres by the half metre would make steps of the road where it falls)
    on = np.einsum("ij,ij->i", Q - C[i][:, [0, 2]], d)
    return (C[i, 3] + np.clip(on, -0.5, 0.5)) % LAP, C[i, 1], off


def main():
    kn5 = kn5io.Model(sys.argv[1])
    ai = sys.argv[2] if len(sys.argv) > 2 else Path(sys.argv[1]).parent / "guapore" / "ai" / "fast_lane.ai"
    L = lap_line(ai)
    meshes = [m for m in kn5.meshes if m["name"].startswith((*LAP_ROADS, PIT_LANE, PIT_APRON))]
    roads = np.concatenate([m["v"][:, :3] for m in meshes])
    on_lap = np.concatenate([np.full(len(m["v"]), m["name"] in LAP_ROADS) for m in meshes])
    ground = np.concatenate([m["v"][:, :3] for m in kn5.meshes if m["name"].startswith("1GRASS")])
    x0, x1, z0, z1 = AREA
    keep = (ground[:, 0] > x0 - 20) & (ground[:, 0] < x1 + 20) & (ground[:, 2] > z0 - 20) & (ground[:, 2] < z1 + 20)
    ground = ground[keep]
    X, Z = np.meshgrid(np.arange(x0, x1 + CELL / 2, CELL), np.arange(z0, z1 + CELL / 2, CELL))
    Q = np.c_[X.ravel(), Z.ravel()]
    # (each cell from the floor's own triangle there, the ground's or a road's: what the build adds this edit to. Where the
    # model has none, under the rumbles: between the points round it)
    before = floor_at([m for m in kn5.meshes if m["name"].startswith(("1GRASS", "1ROAD"))], X, Z).ravel()
    known = np.concatenate([ground, roads])
    for how in ("linear", "nearest"):
        miss = np.isnan(before)
        before[miss] = griddata(known[:, [0, 2]], known[:, 1], Q[miss], method=how)

    # ---- the road: its height and its cross-fall, at its own points and at the cells under it
    # (about the middle of the lap's roads, as the track has them, not the racing line; lap metres from the AI line)
    track = json.loads(TRACK.read_text(encoding="utf-8"))
    by_name = {r["name"]: r for r in track["roads"]}
    M = np.concatenate([wall_points(by_name[n])[:-1] for n in LAP_ROADS])
    lap_i = LinearNDInterpolator(roads[on_lap][:, [0, 2]], roads[on_lap][:, 1])
    C = np.c_[M[:, 0], lap_i(M[:, 0], M[:, 1]), M[:, 1], lap_metres(L, M)]
    height, camber = profile()

    def road_change(P, y):
        s, _, off = sections(C, P)
        return height(s) - off * np.tan(np.radians(camber(s))) - y

    def lap_height(P):
        s, _, off = sections(C, P)
        return height(s) - off * np.tan(np.radians(camber(s)))

    lane_height = pit_lane(wall_points(by_name[PIT_LANE]), cKDTree(roads[on_lap][:, [0, 2]]), lap_height, C)
    rd = np.zeros(len(roads))
    rd[on_lap] = road_change(roads[on_lap][:, [0, 2]], roads[on_lap][:, 1])
    rd[~on_lap] = lane_height(roads[~on_lap][:, [0, 2]]) - roads[~on_lap][:, 1]
    dq, iq = cKDTree(roads[:, [0, 2]]).query(Q)
    under = dq < ROAD_M
    d = np.zeros(len(Q))
    lap_under = under & on_lap[iq]
    d[lap_under] = road_change(Q[lap_under], before[lap_under])
    lane_under = under & ~on_lap[iq]
    d[lane_under] = lane_height(Q[lane_under]) - before[lane_under]
    edge = roads[iq, 1] + rd[iq]  # the road's edge as it is made
    e = np.maximum(dq - ROAD_M, 0)
    bed = json.loads(BED.read_text(encoding="utf-8"))
    objs = track["objects"]["objects"]
    wall = next(o for o in objs if o["name"] == WALL)
    E = wall_points(wall)
    ib = cKDTree(roads[:, [0, 2]]).query(E)[1]
    out = E - roads[ib][:, [0, 2]]
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    dc, ic = cKDTree(E).query(Q)
    behind = np.einsum("ij,ij->i", Q - E[ic], out[ic])
    # the road's change spread smoothly over the ground beside it (Laplace's equation between the roads, nothing FADE_M out)
    held, at_tyres = tyre_ground(Q, track["objects"]["objects"], roads, on_lap, rd, before)
    held &= ~under
    moved = sheet(np.where(under, d, np.where(held, at_tyres, 0.0)), under | held | (e >= FADE_M), X.shape)
    off_road = ~under
    d[off_road] = moved[off_road]

    # ---- the infield round the big tree
    middle = np.array(bed["middle"], float)
    radius = float(bed["radius"])
    rel = Q - middle
    r = np.linalg.norm(rel, axis=1)
    ring = (r > radius + 0.25) & (r < radius + 0.6)
    bed_top = float(np.median(bed_top_of(Path(sys.argv[1]).parent / "track_objects.kn5")))
    # (the bed, its wall and the ground in front of it, as one piece: the sheet's mean there)
    d_bed = float(moved[(r < radius + WALL_FRONT_M) & off_road].mean())
    level = bed_top + d_bed - PLATEAU_UNDER_M
    foot = float(np.median(before[ring & in_wall(rel, bed) & off_road])) + d_bed
    inside = contains_xy(Polygon(PLATEAU), Q[:, 0], Q[:, 1])
    out_m = np.where(inside, 0.0, cKDTree(edge_points(PLATEAU)).query(Q)[0])
    wp = 1 - ease(out_m / PLATEAU_EASE_M)
    # (in front of the wall, down to its foot; past its ends, eased back to the plateau)
    ws = wall_weight(rel, bed) * (r > radius)
    p_level = level + (foot - level) * ws
    Wp = np.maximum(np.abs(p_level - edge) / SLOPE, BANK_MIN_M)
    plateau = edge + (p_level - edge) * ease((e - VERGE_M) / Wp)
    d_plat = np.where(off_road, plateau - before, d)
    d = d + (d_plat - d) * wp * off_road
    # (the bed itself and the ground in front of its wall: as tools/tree_bed.py made them)
    clear = np.maximum(ease((r - radius - BED_CLEAR_M) / 1.0), 0)
    front = ease((r - radius - WALL_FRONT_M) / 1.5)
    keep_bed = np.where(ws > 0, np.minimum(clear, front + (1 - ws)), clear)
    d[off_road] = (d_bed + (d - d_bed) * keep_bed)[off_road]

    # ---- the yard behind the stone wall: no higher than the wall's top
    in_yard = contains_xy(Polygon(YARD), Q[:, 0], Q[:, 1])
    out_y = np.where(in_yard, 0.0, cKDTree(edge_points(YARD)).query(Q)[0])
    wc = ease((dc - CAP_FROM_M) / CAP_EASE_M) * (behind > 0) * (1 - ease(out_y / YARD_EASE_M)) * (ic > 0)
    now = before + d
    cap = float(height(np.arange(60, 120)).max()) + CAP_OVER_M
    d += np.minimum(cap - now, 0) * wc * off_road

    # ---- each road's own plane carried on past its edge, eased into the ground beside it
    by = np.flatnonzero(off_road & (dq < COLLAR_M + COLLAR_EASE_M))
    to_lap = cKDTree(roads[on_lap][:, [0, 2]]).query(Q[by])[0]
    to_lane = cKDTree(roads[~on_lap][:, [0, 2]]).query(Q[by])[0]
    share = np.clip(0.5 + (to_lane - to_lap) / COLLAR_SWITCH_M, 0, 1)  # (the lap's road's in it)
    plane = lane_height(Q[by]) * (1 - share) + lap_height(Q[by]) * share
    d[by] += (plane - before[by] - d[by]) * (1 - ease((dq[by] - COLLAR_M) / COLLAR_EASE_M))

    d = np.nan_to_num(d).reshape(X.shape).astype(np.float32)
    np.savez(OUT, x0=np.float64(x0), z0=np.float64(z0), cell=np.float64(CELL), d=d)
    print(
        f"{OUT.name}: {d.shape[1]} x {d.shape[0]} cells of {CELL} m, raised up to {d.max():.2f} m, lowered up to {-d.min():.2f} m"
    )
    print(f"the tree's plateau at {level:.2f}, its wall's foot {foot:.2f}; the yard no higher than {cap:.2f}")
    for a in range(0, int(LAP), 25):
        print(f"  s {a:3d}: road at {float(height(a)):+.2f} m, camber {float(camber(a)):+.1f} deg")


def pit_lane(M, lap, lap_height, C):
    """The pit lane's height anywhere on it and its apron: M its middle, lap a tree of the lap road's points."""
    s, _, off = sections(C, M)
    far = lap.query(M)[0]
    n = len(M)
    beside = lap_height(
        M - (M - C[cKDTree(C[:, [0, 2]]).query(M)[1]][:, [0, 2]]) * np.maximum(1 - 3 / np.abs(off), 0)[:, None]
    )
    want, weight = beside.copy(), np.full(n, 1e-4)
    in_hall = contains_xy(Polygon(PIT_HALL), M[:, 0], M[:, 1])
    weight[in_hall] = 0.02
    low = (far > 1.5) & (s > PIT_LOW_LAP[0]) & (s < PIT_LOW_LAP[1]) & ~in_hall & (np.arange(n) < n / 2)
    want[low] -= PIT_LOW_M
    weight[low] = 0.02
    # (past the hall, down to the pit exit: as measured)
    ends = np.array([cKDTree(M).query(q[:2])[1] for q in PIT_EXIT])
    out = np.arange(ends[0], ends[-1] + 1)
    want[out] = np.interp(out, ends, [q[2] for q in PIT_EXIT])
    weight[out] = 0.02
    joins = far < ROAD_M
    want[joins] = lap_height(M[joins])
    weight[joins] = 50.0
    # (the smoothest line through them: its bend's change the least)
    one = coo_matrix((np.ones(n - 1), (np.arange(n - 1), np.arange(1, n))), shape=(n - 1, n)) - coo_matrix(
        (np.ones(n - 1), (np.arange(n - 1), np.arange(n - 1))), shape=(n - 1, n)
    )
    step = float(np.linalg.norm(np.diff(M, axis=0), axis=1).mean())
    bend = (one.tocsr()[: n - 2, : n - 1] @ one.tocsr()) / step**2
    jerk = (one.tocsr()[: n - 3, : n - 2] @ bend) / step
    W = coo_matrix((weight, (np.arange(n), np.arange(n))), shape=(n, n))
    y = spsolve((W + PIT_STIFF * 0.01 * (bend.T @ bend) + PIT_STIFF * (jerk.T @ jerk)).tocsc(), weight * want)
    print(
        f"pit lane: bends up to {np.abs(bend @ y).max():.4f} a metre, grade {100 * np.abs(one @ y).max() / step:.1f}%"
    )
    middle = cKDTree(M)

    def at(P):
        # (the mean of the lane's points round about, so it has no crease inside its bends; the lap's road's plane near it)
        d, i = middle.query(P, k=60)
        w = np.exp(-((d - d[:, :1]) ** 2) / 2 / 1.5**2)
        own = (y[i] * w).sum(1) / w.sum(1)
        near = 1 - ease(lap.query(P)[0] / PIT_MEETS_M)
        return own + (lap_height(P) - own) * near

    return at


def tyre_ground(Q, objs, roads, on_lap, rd, before):
    """The cells under the tyre walls, and the change that brings the ground there to its measured height."""
    walls = []
    edges = cKDTree(roads[:, [0, 2]])
    lap = np.flatnonzero(on_lap)
    lap_edges = cKDTree(roads[lap][:, [0, 2]])
    lane = np.flatnonzero(~on_lap)
    lane_edges = cKDTree(roads[lane][:, [0, 2]])
    found = set()

    def spans(P, table, name):
        """Whether each point of a wall is in a part the table lists, and what the table says of it (its third, else 1)."""
        says = np.zeros(len(P))
        for k, (a, b, *v) in enumerate(table):
            da, ia = cKDTree(P).query(a)
            db, ib = cKDTree(P).query(b)
            if max(da, db) < TYRES_AT_M:
                says[min(ia, ib) : max(ia, ib) + 1] = v[0] if v else 1.0
                found.add((name, k))
        return says

    for o in objs:
        if not o.get("model", "").startswith("tyre_stack") or len(o["curve"]) < 2:
            continue
        P = wall_points(o)
        low = spans(P, TYRES_OFF, "TYRES_OFF")
        by_lap = spans(P, TYRES_BY_LAP, "TYRES_BY_LAP") > 0
        alone = spans(P, TYRES_ALONE, "TYRES_ALONE") > 0
        between = spans(P, TYRES_BETWEEN, "TYRES_BETWEEN") > 0
        far, i = edges.query(P)
        far_lap, i_lap = lap_edges.query(P)
        far, i = np.where(by_lap, far_lap, far), np.where(by_lap, lap[i_lap], i)
        keep = (far < TYRES_REACH_M) & ~alone
        # (its rows, each a spacing further to its right; the room for a bank between the road and the nearest's feet)
        along = np.gradient(P, axis=0) if len(P) > 1 else np.zeros_like(P)
        along /= np.linalg.norm(along, axis=1, keepdims=True) + 1e-12
        right = np.c_[along[:, 1], -along[:, 0]]
        rows = [P + right * r * (o.get("spacing") or TYRES_SPACING_M) for r in range(max(int(o.get("rows") or 1), 1))]
        room = np.min([edges.query(R)[0] for R in rows], axis=0) - TYRES_FOOT_M - COLLAR_M
        level = roads[i, 1] + rd[i] + low * ease(room / COLLAR_EASE_M)
        # (between two roads: on the line from one's edge to the other's)
        far_lane, i_lane = lane_edges.query(P)
        share = far_lane / (far_lap + far_lane + 1e-9)  # (the lap's road's in it)
        by_lap_y, by_lane_y = roads[lap[i_lap], 1] + rd[lap[i_lap]], roads[lane[i_lane], 1] + rd[lane[i_lane]]
        even = by_lap_y * share + by_lane_y * (1 - share)
        level = np.where(between, even, level)
        walls += [np.c_[R, level][keep] for R in rows]
    for line in TYRE_GROUND:
        G = np.array(line)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G[:, :2], axis=0), axis=1))]
        at = np.arange(0, s[-1], 0.25)
        walls.append(np.column_stack([np.interp(at, s, G[:, k]) for k in range(3)]))
    for name, table in (
        ("TYRES_OFF", TYRES_OFF),
        ("TYRES_BY_LAP", TYRES_BY_LAP),
        ("TYRES_BETWEEN", TYRES_BETWEEN),
        ("TYRES_ALONE", TYRES_ALONE),
    ):
        for k, row in enumerate(table):
            if (name, k) not in found:
                print(
                    f"{name}: no tyre wall from {row[0]} to {row[1]} (moved in the editor? give it the wall's points there)"
                )
    W = np.concatenate(walls)
    # (smoothed along them: the mean of the points round each cell)
    tree = cKDTree(W[:, :2])
    near = tree.query(Q)[0] < TYRES_HALF_M
    change = np.zeros(len(Q))
    cells = np.flatnonzero(near)
    change[cells] = [W[j, 2].mean() for j in tree.query_ball_point(Q[cells], 1.5)] - before[cells]
    return near, change


def floor_at(meshes, X, Z):
    """The built floor's height at the grid's points: each from the triangle it lies in (the higher of two), NaN in none."""
    x0, z0 = X[0, 0], Z[0, 0]
    nz, nx = X.shape
    out = np.full(X.shape, np.nan)
    for m in meshes:
        T = m["v"][:, :3][m["f"]].astype(float)
        lo = np.ceil((T[:, :, [0, 2]].min(1) - (x0, z0)) / CELL - 1e-9).astype(int)
        hi = np.floor((T[:, :, [0, 2]].max(1) - (x0, z0)) / CELL + 1e-9).astype(int)
        lo, hi = np.maximum(lo, 0), np.minimum(hi, (nx - 1, nz - 1))
        for t, a, b in zip(*(v[(lo <= hi).all(1)] for v in (T, lo, hi)), strict=True):
            gx, gz = np.meshgrid(x0 + np.arange(a[0], b[0] + 1) * CELL, z0 + np.arange(a[1], b[1] + 1) * CELL)
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t
            det = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz)
            if abs(det) < 1e-12:
                continue
            u = ((bz - cz) * (gx - cx) + (cx - bx) * (gz - cz)) / det
            v = ((cz - az) * (gx - cx) + (ax - cx) * (gz - cz)) / det
            inside = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
            block = out[a[1] : b[1] + 1, a[0] : b[0] + 1]
            block[inside] = np.fmax(block[inside], (u * ay + v * by + (1 - u - v) * cy)[inside])
    return out


def bed_top_of(path):
    """The bed's top: its model's highest points (in the build's track_objects.kn5)."""
    m = kn5io.Model(str(path))
    v = np.concatenate([x["v"][:, :3] for x in m.meshes if x["name"].endswith("TREE_BED_BED")])
    return v[v[:, 1] > v[:, 1].max() - 0.02, 1]


def sheet(values, fixed, shape):
    """Values on the grid's unfixed cells solving Laplace's equation, the fixed cells' values held."""
    n = values.size
    free = np.flatnonzero(~fixed)
    index = np.full(n, -1)
    index[free] = np.arange(len(free))
    nz, nx = shape
    r, c = np.divmod(free, nx)
    rows, cols, vals = [np.arange(len(free))], [np.arange(len(free))], [np.zeros(len(free))]
    b = np.zeros(len(free))
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        rr, cc = r + dr, c + dc
        ok = (rr >= 0) & (rr < nz) & (cc >= 0) & (cc < nx)
        vals[0][ok] += 1
        k = rr[ok] * nx + cc[ok]
        j = index[k]
        own = np.flatnonzero(ok)
        is_free = j >= 0
        rows.append(own[is_free])
        cols.append(j[is_free])
        vals.append(-np.ones(is_free.sum()))
        np.add.at(b, own[~is_free], values[k[~is_free]])
    A = coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(len(free), len(free)))
    out = values.astype(float).copy()
    out[free] = spsolve(A.tocsr(), b)
    return out


def wall_angle(rel):
    return np.degrees(np.arctan2(rel[:, 0], rel[:, 1])) % 360  # heading: from +z toward +x


def in_wall(rel, bed):
    a = wall_angle(rel)
    lo, hi = sorted(bed["ends"])
    return (a >= lo) & (a <= hi)


def wall_weight(rel, bed):
    a = wall_angle(rel)
    lo, hi = sorted(bed["ends"])
    past = np.maximum(lo - a, a - hi).clip(min=0)
    return 1 - ease(past / WALL_END_DEG)


def edge_points(poly, step=0.5):
    P = np.array(poly + poly[:1], float)
    out = []
    for a, b in zip(P, P[1:], strict=False):
        n = max(int(np.linalg.norm(b - a) / step), 1)
        out.append(a + (b - a) * np.linspace(0, 1, n, endpoint=False)[:, None])
    return np.concatenate(out)


if __name__ == "__main__":
    main()
