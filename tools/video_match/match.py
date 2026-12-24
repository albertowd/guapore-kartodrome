"""The track rendered as an onboard video saw it: each frame's camera, from a structure from motion of the lap
(its poses laid on the track), put at the same height over the built road and aimed the same way, the track rendered
round it (render.mjs) and bent into the camera's fisheye, beside the video's frame. Where the two differ, so does the
track: its rises and falls first of all.

    python tools/video_match/match.py views <aligned.json> <frames dir> <out dir> [--every 20] [--names f00010.jpg,...]
    node tools/video_match/render.mjs <out dir>/views.json
    python tools/video_match/match.py compose <out dir>

aligned.json is a lap's reconstruction laid on the track (each frame's eye, forward and down in the track's metres,
the camera's OPENCV_FISHEYE parameters); the frames those of the reconstruction. Needs the Assetto Corsa build
(build/ac) for the road's heights.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kn5io import Model  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
# the views round each frame's camera: degrees off its heading and its pitch, each this wide, this many pixels square
YAWS = (-80, -40, 0, 40, 80)
PITCHES = (-55, -15, 25)
FOV = 80
SIZE = 900


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def road_heights():
    """The built roads' surface (AC's track.kn5, its 1ROAD_ meshes): a height at any x, z near them."""
    ac = next((ROOT / "build/ac/content/tracks").iterdir())
    m = Model(str(ac / "track.kn5"))
    v = np.concatenate([x["v"][:, :3] for x in m.meshes if x["name"].startswith("1ROAD_")])
    tree = cKDTree(v[:, [0, 2]])

    def at(x, z):
        d, i = tree.query(np.c_[x, z], k=6)
        w = 1 / np.maximum(d, 0.05)
        return (v[i, 1] * w).sum(1) / w.sum(1)

    return at


def camera_height(frames, ground):
    """The camera's height over the ground under it, as the reconstruction has it: the ground points round each
    frame's eye fitted to a plane (the kart hides the ground right under it); the median over the lap."""
    tree = cKDTree(ground[:, [0, 2]])
    hs = []
    for f in frames:
        e = np.array(f["eye"])
        i = tree.query_ball_point([e[0], e[2]], 7)
        if len(i) < 30:
            continue
        g = ground[i]
        A = np.c_[g[:, 0], g[:, 2], np.ones(len(g))]
        c, *_ = np.linalg.lstsq(A, g[:, 1], rcond=None)
        r = g[:, 1] - A @ c
        keep = np.abs(r) < 3 * np.median(np.abs(r)) + 1e-6
        c, *_ = np.linalg.lstsq(A[keep], g[keep, 1], rcond=None)
        hs.append(e[1] - (c[0] * e[0] + c[1] * e[2] + c[2]))
    return float(np.median(hs)), len(hs)


def basis(f):
    fwd = unit(np.array(f["forward"], float))
    down = np.array(f["down"], float)
    down = unit(down - fwd * (down @ fwd))
    right = np.cross(down, fwd)
    return right, down, fwd


def views(args):
    al = json.loads(Path(args.aligned).read_text(encoding="utf-8"))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    ground = np.load(Path(args.aligned).parent / "ground.npy")
    h, n = camera_height(al["frames"], ground)
    print(f"the camera {h:.2f} m over the ground (from {n} frames)")
    at = road_heights()
    frames = al["frames"]
    chosen = [f for f in frames if f["name"] in args.names.split(",")] if args.names else frames[:: args.every]
    vs, meta = [], []
    for f in chosen:
        e = np.array(f["eye"], float)
        eye = [e[0], float(at([e[0]], [e[2]])[0]) + h, e[2]]
        _, _, fwd = basis(f)
        heading = np.arctan2(fwd[0], fwd[2])
        pitch = np.arcsin(np.clip(fwd[1], -1, 1))
        for yi, y in enumerate(YAWS):
            for pi, p in enumerate(PITCHES):
                a, b = heading + np.radians(y), np.clip(pitch + np.radians(p), np.radians(-85), np.radians(85))
                d = [np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)]
                vs.append({"name": f"{Path(f['name']).stem}_{yi}{pi}", "eye": eye,
                           "target": [eye[k] + d[k] * 10 for k in range(3)], "fov": FOV, "size": [SIZE, SIZE]})
        meta.append({**f, "render_eye": eye})
    (out / "views.json").write_text(json.dumps({"out": str(out.resolve()), "views": vs}), encoding="utf-8")
    frames_dir = str(Path(args.frames).resolve())
    (out / "frames.json").write_text(json.dumps({"camera": al["camera"], "frames_dir": frames_dir, "height": h, "frames": meta}),
                                     encoding="utf-8")
    print(f"{len(vs)} views of {len(meta)} frames: node tools/video_match/render.mjs {out / 'views.json'}")


def fisheye_rays(cam, w, h):
    """Each pixel's ray in the camera (x right, y down, z ahead) under COLMAP's OPENCV_FISHEYE:
    theta_d = theta (1 + k1 theta^2 + ... + k4 theta^8)."""
    fx, fy, cx, cy, k1, k2, k3, k4 = cam["params"]
    sx, sy = w / cam["size"][0], h / cam["size"][1]
    u, v = np.meshgrid((np.arange(w) + 0.5) / sx, (np.arange(h) + 0.5) / sy)
    a, b = (u - cx) / fx, (v - cy) / fy
    rd = np.hypot(a, b)
    th = rd.copy()
    for _ in range(12):
        t2 = th * th
        f = th * (1 + k1 * t2 + k2 * t2**2 + k3 * t2**3 + k4 * t2**4) - rd
        df = 1 + 3 * k1 * t2 + 5 * k2 * t2**2 + 7 * k3 * t2**3 + 9 * k4 * t2**4
        th = np.clip(th - f / df, 0, np.pi * 0.95)
    s = np.where(rd > 1e-9, np.sin(th) / np.maximum(rd, 1e-9), 1)
    return np.dstack([a * s, b * s, np.cos(th)])


def compose(args):
    out = Path(args.out)
    meta = json.loads((out / "frames.json").read_text(encoding="utf-8"))
    vs = {v["name"]: v for v in json.loads((out / "views.json").read_text(encoding="utf-8"))["views"]}
    w, h = 960, 720
    rays = fisheye_rays(meta["camera"], w, h)
    for f in meta["frames"]:
        stem = Path(f["name"]).stem
        right, down, fwd = basis(f)
        world = rays[..., :1] * right + rays[..., 1:2] * down + rays[..., 2:] * fwd
        img = np.zeros((h, w, 3), np.float32)
        best = np.full((h, w), -2.0)
        for name, v in vs.items():
            if not name.startswith(stem + "_"):
                continue
            ax = unit(np.array(v["target"]) - np.array(v["eye"]))
            r = unit(np.cross(ax, [0, 1, 0]))
            u = np.cross(r, ax)
            t = 1 / np.tan(np.radians(v["fov"]) / 2)
            dz = world @ ax
            take = (dz > best) & (dz > 0.2)
            if not take.any():
                continue
            px = (world @ r) / np.maximum(dz, 1e-6) * t
            py = (world @ u) / np.maximum(dz, 1e-6) * t
            inside = take & (np.abs(px) < 1) & (np.abs(py) < 1)
            pic = np.asarray(Image.open(out / f"{name}.png").convert("RGB"), np.float32)
            H, W = pic.shape[:2]
            cx = np.clip(((px + 1) / 2 * W).astype(int), 0, W - 1)
            cy = np.clip(((1 - py) / 2 * H).astype(int), 0, H - 1)
            img[inside] = pic[cy[inside], cx[inside]]
            best[inside] = dz[inside]
        video = np.asarray(Image.open(Path(meta["frames_dir"]) / f["name"]).convert("RGB").resize((w, h)), np.float32)
        blend = video * 0.5 + img * 0.5
        sheet = np.concatenate([video, img, blend], axis=1).astype(np.uint8)
        Image.fromarray(sheet).save(out / f"match_{stem}.jpg", quality=88)
    print(f"{len(meta['frames'])} frames matched in {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("views")
    for name in ("aligned", "frames", "out"):
        a.add_argument(name)
    a.add_argument("--every", type=int, default=20)
    a.add_argument("--names", default="")
    b = sub.add_parser("compose")
    b.add_argument("out")
    args = ap.parse_args()
    {"views": views, "compose": compose}[args.cmd](args)
