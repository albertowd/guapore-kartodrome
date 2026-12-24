"""What covers the ground, for the build to read in place of the satellite photo: source/textures/ground_covers.png (the track
file's ground.covers; the editor goes on showing the photo).

The photo misleads it round the kart track: worn grass it took for bare earth, the kerbs' and the asphalt's edges, the shadow
and the lean of the pit hall's roof over the strip before it. The videos show grass on all of it. So the whole of the circuit
(LAWN) is painted grass, in the photo's own grass colour there, made even; the rest is the photo as it is.

    python tools/ground_covers.py
"""

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parent.parent
PHOTO = ROOT / "source" / "textures" / "satellite.jpg"
OUT = ROOT / "source" / "textures" / "ground_covers.png"
TRACK = ROOT / "tools" / "reference" / "track.json"

# the circuit's grass (x west, z north): from the race control along the pit exit's stone wall (its line in track.json, a point
# every 5 m from -25.5 to -80.5: move them with it), round behind the outer tyre walls to the pit entry, and back along the pit
# hall's front
LAWN = [
    (-1.9, -7.1), (-1.7, -6.2), (-9.4, -1.5), (-12.0, -0.5), (-16.5, -0.8), (-20.5, -5.6),
    (-25.5, -1.7), (-28.3, 2.5), (-31.0, 6.9), (-34.0, 11.1), (-37.3, 15.0), (-41.0, 18.5), (-45.1, 21.6), (-49.6, 24.0),
    (-54.3, 26.0), (-59.1, 27.9), (-63.8, 29.9), (-68.3, 32.3), (-72.7, 35.0), (-76.9, 37.9), (-80.5, 41.5),
    (-84.2, 46.0), (-91.1, 59.2), (-90.6, 70.0), (-80.0, 86.5), (-62.0, 98.5),
    (-42.0, 102.5), (-22.0, 100.0), (5.0, 87.0), (16.0, 78.0), (19.0, 66.0), (25.0, 60.0), (38.0, 63.0),
    (52.0, 61.0), (70.0, 49.0), (90.0, 33.5), (101.0, 18.0), (107.0, 3.0), (106.0, -12.0), (101.0, -29.0),
    (95.0, -31.0), (91.5, -31.0), (84.5, -38.5), (77.5, -43.0), (70.0, -44.5),
    (61.7, -45.6),
]  # fmt: skip
EASE_M = 0.6  # its edge, softened over this
EVEN_M = 14.0  # the photo's grass colour evened over this
GRASS = np.array([112.0, 126.0, 70.0])  # the videos' grass, as light as the photo's
OWN = 0.45  # the share of the photo's own colour in it


def main():
    span = json.loads(TRACK.read_text(encoding="utf-8"))["satellite_span"]
    photo = Image.open(PHOTO).convert("RGB")
    size = photo.width
    px = size / span  # pixels a metre
    rgb = np.asarray(photo).astype(np.float32)
    area = Image.new("L", photo.size, 0)
    ImageDraw.Draw(area).polygon([((span / 2 - x) * px, (span / 2 - z) * px) for x, z in LAWN], fill=255)
    share = gaussian_filter(np.asarray(area).astype(np.float32) / 255, EASE_M * px)[..., None]
    # the photo's grass round each place: what is plainly green and in the light
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    green = ((g > r + 6) & (g > b + 20) & (r + g + b > 270)).astype(np.float32)
    weight = gaussian_filter(green, EVEN_M * px) + 1e-4
    own = np.stack([gaussian_filter(rgb[..., k] * green, EVEN_M * px) / weight for k in range(3)], axis=-1)
    lawn = GRASS * (1 - OWN) + own * OWN
    out = rgb * (1 - share) + lawn * share
    Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(OUT, optimize=True)
    print(f"{OUT.name}: {size} px, {(share > 0.5).sum() / px**2:.0f} m2 of it painted grass")


if __name__ == "__main__":
    main()
