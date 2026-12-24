"""The raised bed round the big tree inside the long left before the last corner: the ground under it (terrain/tree_bed.npz, a
raster edit) and where its top lies (terrain/tree_bed_top.json, for the editor's guapore_tree_bed).

A 2013 video from beside the track (jnqWF2SWY10) shows the tree on a round bed of grass, held up on the track's side by a
low curved wall of rough stones (TREE_BED_WALL in track.json, the stone wall at 0.7 m), its top flat at the wall's top,
its back sloping down to the ground. Google's heights have none of it.

The ground's own mesh is laid in 2 m triangles, too coarse for a flat round top with a crisp edge: the top is a model of
its own (the editor's guapore_tree_bed, a flat round of grass at the wall's top, sloping down round its back), and this
edit only levels the ground under the wall, so every panel of it stands on one foot and the wall's top is level with the
bed's:

- The foot: Google's ground along the wall's front, its mean.
- Level at the foot: everything inside the wall's front, and the ground out from it for OUT_M (round its ends too), then
  eased back to Google's over EASE_M; never under the roads.
- The bed's top has no picture of its own: the editor's model takes the generated ground's material, mapped as the ground
  is (u = 0.5 - x / 1000, v = 0.5 - z / 1000: the json's span), so its grass is the ground's round it. (A square cut from
  the satellite picture was a different green.)

The ground before is read from the built track (this edit off: take it out of terrain.json and build before running it
again):

    python tools/tree_bed.py <track.kn5>
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import griddata
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))
import kn5io  # noqa: E402
from east_bank import ease, points  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TRACK = ROOT / "tools" / "reference" / "track.json"
TERRAIN = ROOT / "tools" / "reference" / "terrain"
OUT = TERRAIN / "tree_bed.npz"
TOP = TERRAIN / "tree_bed_top"
SPAN = 1000.0  # metres the ground's picture covers, round the middle
WALL = "TREE_BED_WALL"
WALL_TOP = 1.0  # the wall's model: its top at scale 1
HALF = 0.18  # the wall's model: its front this far out from its line
CELL = 0.5
SIZE = 30.0  # the edit's side, round the bed's middle
OUT_M = 1.5  # the ground level with the wall's foot this far out from its front
EASE_M = 1.5  # then eased back to Google's over this
ROAD_M = 0.3  # never within this of a road


def main():
    kn5 = kn5io.Model(sys.argv[1])
    track = json.loads(TRACK.read_text(encoding="utf-8"))
    wall = next(o for o in track["objects"]["objects"] if o["name"] == WALL)
    E = points(wall)
    # (the arc's middle and radius: a circle through its points, least squares)
    A = np.c_[2 * E, np.ones(len(E))]
    (cx, cz, c), *_ = np.linalg.lstsq(A, (E**2).sum(1), rcond=None)
    centre = np.array([cx, cz])
    radius = np.sqrt(c + cx**2 + cz**2)
    height = (wall.get("scale") or [1, 1, 1])[1] * WALL_TOP
    out = (E - centre) / np.linalg.norm(E - centre, axis=1, keepdims=True)
    F = E + out * HALF  # (its front)

    ground = np.concatenate([m["v"][:, :3] for m in kn5.meshes if m["name"].startswith("1GRASS")])
    roads = np.concatenate([m["v"][:, :3] for m in kn5.meshes if m["name"].startswith("1ROAD")])
    ground = ground[np.linalg.norm(ground[:, [0, 2]] - centre, axis=1) < SIZE]
    roads = roads[np.linalg.norm(roads[:, [0, 2]] - centre, axis=1) < SIZE + 5]
    x0, z0 = centre - SIZE / 2
    X, Z = np.meshgrid(np.arange(x0, x0 + SIZE + CELL / 2, CELL), np.arange(z0, z0 + SIZE + CELL / 2, CELL))
    before = griddata(ground[:, [0, 2]], ground[:, 1], (X, Z), method="linear")
    foot = griddata(ground[:, [0, 2]], ground[:, 1], F, method="linear").mean()

    Q = np.c_[X.ravel(), Z.ravel()]
    r = np.linalg.norm(Q - centre, axis=1)
    f, _ = cKDTree(F).query(Q)
    level = np.where(r <= radius + HALF, 1.0, 1 - ease((f - OUT_M) / EASE_M))
    d = (foot - before.ravel()) * level
    dq, _ = cKDTree(roads[:, [0, 2]]).query(Q)
    d[dq < ROAD_M] = 0
    d = np.nan_to_num(d).reshape(X.shape).astype(np.float32)
    np.savez(OUT, x0=np.float64(x0), z0=np.float64(z0), cell=np.float64(CELL), d=d)

    # ---- where the bed's top lies, for its model
    where = {
        "middle": [round(float(cx), 3), round(float(cz), 3)],
        "radius": round(float(radius), 3),
        "height": round(float(height), 3),
        "ends": [round(float(np.degrees(np.arctan2(*(E[i] - centre)))), 1) for i in (0, -1)],
        # (metres the ground's picture covers: the model's top mapped as the ground is)
        "span": SPAN,
    }
    TOP.with_suffix(".json").write_text(json.dumps(where, indent=1) + "\n", encoding="utf-8")
    print(
        f"{OUT.name}: {d.shape[1]} x {d.shape[0]} cells of {CELL} m round ({cx:.2f}, {cz:.2f}), the wall {radius:.2f} m out, "
        f"its foot {foot:.2f} m, its top {foot + height:.2f} m; raised up to {d.max():.2f} m, lowered up to {-d.min():.2f} m; "
        f"{TOP.name}.json"
    )


if __name__ == "__main__":
    main()
