"""The dirt road behind the pit building and along the stone wall, flat from the foot of the pit building's back wall:
terrain/dirt_road.npz, a raster edit (after tools/track_banks.py's).

The road's measured heights (tools/track_banks.py) put the pit lane and its apron 0.6 to 1.1 m under Google's ground, and
carried the ground beside them back to Google's within 20 m: the dirt road along the back of the pit building, south of
it, was left climbing away from the building, over the top of the low blue walls. And the made ground behind the stone
wall (tools/east_bank.py) went up to the wall's top within a few metres of the pit building: a ramp on the dirt road.
The videos show neither:

- 2019 (3J98_wUx56Y), at the pit entry and through the building: the road, the grass past it and its fence's feet at the
  floor's height; people and karts go level through the gap in the back wall (the user's account).
- 2017 (pL8itrblrVY), from the race control: the dirt road along the stone wall by the first corners one flat surface,
  no ramp on it; 2021 (wSLZd5qqWuw, 6:46 and 7:25): open flat ground behind the pit exit's tyres. The user's account: flat
  from the wall's foot at the pit building, the wall low there and holding more ground up towards the east corner.

So:

- The line: the stone wall (STONE_WALL) back from the east corner (TOP_AT_M along it, where the 2021 race shows the
  ground behind the tyres at their top) to its start at the pit building; the pit building's back wall; the apron's
  wall (PIT_WEST_WALL) round the apron.
- The level along the pit building and the apron: the floor's height just inside the line, smoothed along it.
- The level along the stone wall: the floor's at the pit building, flat for FLAT_TO_M (the pit exit: the road at the
  wall's bottom, at the track's height); from there evenly up to the wall's top at TOP_AT_M, the ground made up behind
  the east corner's tyres, a rise too slight to see and none of it a ramp; never over the wall's top. The wall stands
  free beside the road along the pit exit and holds up more of it the farther on.
- Outside the line (south and east of it): down to the level for ROAD_M, the dirt road's width, then eased back to the
  ground as it was over EASE_M: no bank is made between the road and the big circuit, whose road comes down with the
  ground. Never raised: where the ground is under the level already it stays (the strip kept low right behind the stone
  wall, the woods west of the apron).
- Past the line's ends: eased out over EAST_M along the stone wall (on from there the ground behind it is at its top,
  as tools/east_bank.py made it) and over WEST_M past the apron wall's end (the ground by the west straight's tyres is
  the measured one).

The ground before is read from the built track without this edit (take it out of terrain.json and build before running
it again):

    python tools/dirt_road.py <track.kn5>

It also prints the levels every 10 m along the stone wall.
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import griddata
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))
import kn5io  # noqa: E402
from east_bank import WALL_TOP, ease, points  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TRACK = ROOT / "tools" / "reference" / "track.json"
OUT = ROOT / "tools" / "reference" / "terrain" / "dirt_road.npz"
AREA = (-190.0, 190.0, -170.0, 150.0)  # x0, x1, z0, z1
CELL = 0.5
STEP = 0.25  # the line's points this far apart
INSIDE_M = 1.0  # the floor's height read this far inside the line, the stone wall's foot this far before it
SMOOTH_M = 6.0  # and smoothed along it over this
WALL_M = 0.15  # the ground this near the line left as it is (under the walls)
ROAD_M = 11.5  # the dirt road's width from the wall
EASE_M = 60.0  # then back to the ground as it was over this
FLAT_TO_M = 60.0  # the road flat this far along the stone wall: the pit exit, to where its lane meets the lap's road
TOP_AT_M = 110.0  # the road at the stone wall's top this far along it, and on
EAST_M = (5.0, 25.0)  # past the line's east end: level this far, eased out over this
WEST_M = (0.0, 10.0)  # past its west end
FLOORS = ("1ROAD_NEW", "1ROAD_AREA")  # the pit lane and its apron


def main():
    kn5 = kn5io.Model(sys.argv[1])
    track = json.loads(TRACK.read_text(encoding="utf-8"))
    objs = {o["name"]: o for o in track["objects"]["objects"]}
    stone, apron = points(objs["STONE_WALL"]), points(objs["PIT_WEST_WALL"])
    floor = np.concatenate([m["v"][:, :3] for m in kn5.meshes if m["name"].startswith(FLOORS)])
    ground = np.concatenate([m["v"][:, :3] for m in kn5.meshes if m["name"].startswith("1GRASS")])
    x0, x1, z0, z1 = AREA
    ground = ground[
        (ground[:, 0] > x0 - 10) & (ground[:, 0] < x1 + 10) & (ground[:, 2] > z0 - 10) & (ground[:, 2] < z1 + 10)
    ]

    def sides(P):
        """Along a line going west, and to its inside: the floor's side, north of it (x is west, z north)."""
        along = np.gradient(P, axis=0)
        along /= np.linalg.norm(along, axis=1, keepdims=True)
        return along, np.c_[-along[:, 1], along[:, 0]]

    # ---- the pit building's back and the apron's wall: the floor's height
    n = int(np.linalg.norm(apron[0] - stone[0]) / STEP)
    back = np.concatenate([stone[0] + (apron[0] - stone[0]) * np.linspace(0, 1, n, endpoint=False)[:, None], apron])
    near, i = cKDTree(floor[:, [0, 2]]).query(back + sides(back)[1] * INSIDE_M)
    assert near.max() < 2.5, f"no floor within {near.max():.1f} m of the line"
    level_back = gaussian_filter1d(floor[i, 1], SMOOTH_M / STEP, mode="nearest")

    # ---- the stone wall, from its start: its foot (the ground before it) and its top; the road flat for FLAT_TO_M, then
    # evenly up to the top at TOP_AT_M, never over the top
    s = np.arange(len(stone)) * STEP
    before_it = stone + sides(stone[::-1])[1][::-1] * INSIDE_M
    foot = gaussian_filter1d(griddata(ground[:, [0, 2]], ground[:, 1], before_it, method="linear"), SMOOTH_M / STEP)
    top = foot + (objs["STONE_WALL"].get("scale") or [1, 1, 1])[1] * WALL_TOP
    high = int(TOP_AT_M / STEP)
    flat = int(FLAT_TO_M / STEP)
    even = level_back[0] + (top[high] - level_back[0]) * np.clip((s - s[flat]) / (s[high] - s[flat]), 0, 1)
    even = np.where(s > s[high], top, np.minimum(even, top))
    level_stone = np.minimum(gaussian_filter1d(even, SMOOTH_M / STEP, mode="nearest"), top)
    last = high + int(EAST_M[0] / STEP)

    # ---- the whole line, going west, and the ground outside it
    L = np.concatenate([stone[last:0:-1], back])
    level = np.r_[level_stone[last:0:-1], level_back]
    along, inside = sides(L)
    X, Z = np.meshgrid(np.arange(x0, x1 + CELL / 2, CELL), np.arange(z0, z1 + CELL / 2, CELL))
    Q = np.c_[X.ravel(), Z.ravel()]
    before = griddata(ground[:, [0, 2]], ground[:, 1], Q, method="linear")
    d, k = cKDTree(L).query(Q)
    rel = Q - L[k]
    out = -(rel * inside[k]).sum(1)  # metres outside the line
    past = (rel * along[k]).sum(1)  # metres past its end, where the nearest point is one
    weight = (out > WALL_M) * (1 - ease((d - ROAD_M) / EASE_M))
    east, west = k == 0, k == len(L) - 1
    weight[east] *= 1 - ease(-past[east] / EAST_M[1])
    weight[west] *= 1 - ease((past[west] - WEST_M[0]) / WEST_M[1])
    # (only ever lowered: the strip behind the stone wall and the woods west of the apron stay as they are)
    change = np.nan_to_num(weight * np.minimum(level[k] - before, 0)).reshape(X.shape).astype(np.float32)
    np.savez(OUT, x0=np.float64(x0), z0=np.float64(z0), cell=np.float64(CELL), d=change)

    after = before + change.ravel()
    print("the stone wall, metres from the pit building: its foot, its top, the road's level; the ground 6 and 20 m behind")
    behind = cKDTree(Q)
    for j in range(0, last + 1, int(10 / STEP)):
        m = len(stone[last:0:-1]) - j  # (its point in the line)
        m = min(max(m, 0), len(L) - 1)
        q = [behind.query(L[m] - inside[m] * b)[1] for b in (6.0, 20.0)]
        print(
            f"{s[j]:5.0f} m  foot {foot[j]:+.2f}  top {top[j]:+.2f}  level {level_stone[j]:+.2f}   6 m: {before[q[0]]:+.2f} -> "
            f"{after[q[0]]:+.2f}   20 m: {before[q[1]]:+.2f} -> {after[q[1]]:+.2f}"
        )
    road = (out > WALL_M) & (d < ROAD_M) & ~east & ~west
    print(
        f"{OUT.name}: {change.shape[1]} x {change.shape[0]} cells of {CELL} m; the line {len(L) * STEP:.0f} m long, {s[last]:.0f} m "
        f"of it the stone wall's: the road flat for {s[flat]:.0f} m, then up {level_stone[high] - level_back[0]:.2f} m by {s[high]:.0f} m "
        f"({100 * (level_stone[high] - level_back[0]) / (s[high] - s[flat]):.1f} %); the dirt road was up to "
        f"{np.nanmax((before - level[k])[road]):+.2f} m over its level, now {np.nanmax((after - level[k])[road]):+.2f} m; "
        f"lowered up to {-change.min():.2f} m"
    )


if __name__ == "__main__":
    main()
