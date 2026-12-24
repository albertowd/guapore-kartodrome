"""The made ground along the stone wall round the pit exit and the east corner: terrain/east_bank.npz, a raster edit.

The onboard videos (2019, 2023, 2025) show the outside of the east corner built up: a grass verge rising evenly from the
kerb to the tyre walls, and one stone wall from the pit building's corner along the pit exit and on right behind the
corner's tyres, holding up the ground behind it at about its top. Google's heights have none of it.

- In front of the wall (STONE_WALL): the ground from the road's edge up to the wall's foot, eased, the last metre before
  the wall level (where the tyres stand). The foot is the road's height there, smoothed along the wall, and FOOT_M over
  it: so the tyres' line falls evenly round the corner.
- Behind it: level with its foot for LOW_M, rising to its top (its height its scale) over RISE_M, held for HOLD_M, then
  eased back to Google's by EASE_M (never lowered past the low strip); eased in along its first START_M from the pit
  building; over its last END_M down to its foot, and back to Google's by END_M past its end.
  (The build lays the ground away from the roads in triangles 2 m across: a step at the wall would be a slope under the
  tyres. Kept low just behind it, the triangle across the wall is level, and the rise is hidden behind the wall.)

The ground before is read from the built track without this edit (take it out of terrain.json and build before running
it again). The wall is laid along the foot this writes, so lay it first (its line in track.json), run this,
build:

    python tools/east_bank.py <track.kn5>

It also prints the foot's height every few metres along the wall, for the wall and tyres to be checked against.
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.interpolate import griddata
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).parent))
import kn5io  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TRACK = ROOT / "tools" / "reference" / "track.json"
OUT = ROOT / "tools" / "reference" / "terrain" / "east_bank.npz"
AREA = (-200.0, 20.0, -60.0, 150.0)  # x0, x1, z0, z1
CELL = 0.5
STEP = 0.25  # metres between a wall's points
WALL = "STONE_WALL"
FOOT_M = 0.12  # its foot this far over the road's edge
FOOT_SMOOTH_M = 6.0  # its foot's height smoothed along it over this (a Gaussian's sigma)
LEVEL_M = 1.0  # the ground level in front of it this far out (the tyres)
WALL_TOP = 1.0  # the wall's model: its top at scale 1
BACK_M = 0.15  # behind its front face from here (its thickness)
LOW_M, RISE_M = 2.2, 2.2  # behind it: level with its foot, then rising to its top
HOLD_M, EASE_M = 4.0, 30.0  # then its top held, then eased back to Google's
REACH_M = 12.0  # a cell's nearest road no further than this from the wall's road
START_M = 10.0  # the ground behind it made along its first START_M from the pit building, eased in
END_M = 10.0  # the ground behind it down to its foot over its last END_M, and back to Google's by END_M past its end


def ease(t):
    t = np.clip(t, 0, 1)
    return 0.5 - 0.5 * np.cos(np.pi * t)


def points(o):
    """A wall's points every STEP m along its curve (its nodes' handles from them, as the editor has them)."""
    pts = []
    for a, b in zip(o["curve"], o["curve"][1:], strict=False):
        p0, p1 = np.array(a["p"], float), np.array(b["p"], float)
        c0, c1 = p0 + np.array(a.get("out", [0, 0]), float), p1 + np.array(b.get("in", [0, 0]), float)
        t = np.linspace(0, 1, 2000)[:, None]
        q = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c0 + 3 * (1 - t) * t**2 * c1 + t**3 * p1
        pts.append(q[:-1])
    pts.append(np.array([o["curve"][-1]["p"]], float))
    P = np.concatenate(pts)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    at = np.linspace(0, s[-1], max(int(s[-1] / STEP), 1) + 1)
    return np.c_[np.interp(at, s, P[:, 0]), np.interp(at, s, P[:, 1])]


def main():
    kn5 = kn5io.Model(sys.argv[1])
    roads = np.concatenate([m["v"][:, :3] for m in kn5.meshes if m["name"].startswith("1ROAD")])
    ground = np.concatenate([m["v"][:, :3] for m in kn5.meshes if m["name"].startswith("1GRASS")])
    x0, x1, z0, z1 = AREA
    keep = (ground[:, 0] > x0 - 20) & (ground[:, 0] < x1 + 20) & (ground[:, 2] > z0 - 20) & (ground[:, 2] < z1 + 20)
    ground = ground[keep]
    X, Z = np.meshgrid(np.arange(x0, x1 + CELL / 2, CELL), np.arange(z0, z1 + CELL / 2, CELL))
    before = griddata(ground[:, [0, 2]], ground[:, 1], (X, Z), method="linear").ravel()
    Q = np.c_[X.ravel(), Z.ravel()]
    road_tree = cKDTree(roads[:, [0, 2]])
    dq, iq = road_tree.query(Q)
    track = json.loads(TRACK.read_text(encoding="utf-8"))
    objs = track["objects"]["objects"]
    d = np.zeros(len(Q))

    # ---- the verge in front of the wall, the made ground behind it
    wall = next(o for o in objs if o["name"] == WALL)
    E = points(wall)
    _, ib = road_tree.query(E)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]
    foot = ndimage.gaussian_filter1d(roads[ib, 1], FOOT_SMOOTH_M / STEP, mode="nearest") + FOOT_M
    top = foot + (wall.get("scale") or [1, 1, 1])[1] * WALL_TOP * ease((s[-1] - s) / END_M)
    tangent = np.gradient(E, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    out = E - roads[ib][:, [0, 2]]
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    dc, ic = cKDTree(E).query(Q)
    rel = Q - E[ic]
    behind = np.einsum("ij,ij->i", rel, out[ic])
    along = np.einsum("ij,ij->i", rel, tangent[ic])
    mine = np.linalg.norm(roads[iq][:, [0, 2]] - roads[ib[ic]][:, [0, 2]], axis=1) < REACH_M
    last = ic == len(E) - 1
    past = np.where(last, np.maximum(along, 0), 0)
    inside = (ic > 0) & (~last | (past < END_M))  # not before its start; past its end only so far
    # in front: from the road's edge (dq from the nearest road point) to LEVEL_M before the wall
    outward = (
        np.einsum("ij,ij->i", Q - roads[iq][:, [0, 2]], out[ic]) > 0
    )  # (between the road and the wall, not across the road)
    front = mine & inside & outward & (behind < BACK_M) & (dq > 0.05)
    gap = np.maximum(-behind - LEVEL_M, 0)
    t = dq / np.maximum(dq + gap, 1e-6)
    want = roads[iq, 1] + (foot[ic] - roads[iq, 1]) * ease(t)
    d[front] = (want - before)[front]
    # behind: level with its foot, rising to its top, held, eased back
    far = LOW_M + RISE_M + HOLD_M + EASE_M
    # (none before its start, by the pit building; past its end, only so far)
    back = (behind >= BACK_M) & (dc < far) & (ic > 0) & np.where(last & (along > 0), past < END_M, mine)
    b = behind - BACK_M
    # (rising to its top, or to Google's where that is higher: lowered only just behind it)
    up = foot[ic] + (np.maximum(top[ic], before) - foot[ic]) * ease((b - LOW_M) / RISE_M)
    k = ease((b - LOW_M - RISE_M - HOLD_M) / EASE_M)
    k = np.maximum(k, ease(past / END_M))  # past its end
    # eased in along its first START_M from the pit building (but for the low strip, so the foot stays level)
    k = np.maximum(k, ease((START_M - s[ic]) / START_M) * ease((b - LOW_M) / RISE_M))
    want = up + (before - up) * k
    d[back] = (want - before)[back]
    d *= 1 - ease(past / END_M)  # (past its end, eased out)

    d[dq < 0.3] = 0  # (never under the roads)
    d = np.nan_to_num(d).reshape(X.shape).astype(np.float32)
    np.savez(OUT, x0=np.float64(x0), z0=np.float64(z0), cell=np.float64(CELL), d=d)
    print(
        f"{OUT.name}: {d.shape[1]} x {d.shape[0]} cells of {CELL} m, raised up to {d.max():.2f} m, lowered up to {-d.min():.2f} m"
    )
    print(
        "the wall's foot (along it, m: height):",
        ", ".join(f"{s[i]:.0f}: {foot[i]:.2f}" for i in range(0, len(E), 40)),
    )


if __name__ == "__main__":
    main()
