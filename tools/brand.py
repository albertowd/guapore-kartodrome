"""The track's own icon and logo, drawn from its lap: python tools/brand.py

    source/track/ui/icon.png     256 x 256: the lap in white on a red tile over a chequered strip
    source/track/ui/logo.png     600 wide: the tile with the track's name beside it (Assetto Corsa's and Content Manager's
                                 track logo, the editor's for the rFactor 2 loading screens)

In the theme of the circuit's website (autodromodeguapore.com.br): its red and charcoal on white, its chequers and its
heavy Montserrat. The circuit's own emblem is not in them. The lap is the layout's fast line in track.json, north up. Run
it again when the lap changes, then build. tools/social_preview.py draws the same logo over its picture."""
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ac_map import TRACK, crossing, line, stroke
from compass import enu_flat

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'source', 'track', 'ui')
FONT = os.path.join(ROOT, 'tools', 'fonts', 'Montserrat[wght].ttf')
LAYOUT = 'guapore'
RED, DARK, WHITE = (236, 28, 36, 255), (56, 56, 58, 255), (255, 255, 255, 255)
CORNER = .12          # the tile's and the plate's round corners, of their height
FINE = 4              # drawn this many times larger, then reduced: smooth edges


def words(text, px, colour, weight=900):
    """A line of text on nothing, cut to its ink."""
    f = ImageFont.truetype(FONT, px * FINE)
    f.set_variation_by_axes([weight])
    box = f.getbbox(text)
    im = Image.new('RGBA', (box[2] - box[0] + 2 * FINE, box[3] - box[1] + 2 * FINE), colour[:3] + (0,))
    ImageDraw.Draw(im).text((FINE - box[0], FINE - box[1]), text, font=f, fill=colour)
    return im.resize((im.width // FINE, im.height // FINE), Image.Resampling.LANCZOS)


def chequers(d, x0, x1, y, size, colour):
    """Two rows of chequers from x0 to x1, y their top, each square size (a little more or less, to end even)."""
    n = round((x1 - x0) / size)
    wide = (x1 - x0) / n
    for i in range(n):
        for j in (0, 1):
            if (i + j) % 2 == 0:
                d.rectangle((x0 + i * wide, y + j * size, x0 + (i + 1) * wide - 1, y + (j + 1) * size - 1), fill=colour)


def icon(side):
    """The lap on its tile, side pixels square."""
    with open(TRACK, encoding='utf-8') as f:
        layout = json.load(f)['objects']['layouts'][LAYOUT]
    lap = line(layout['lines']['fast']['curve'], True)
    at, ahead = crossing(layout['timing'][0], lap)
    big = side * FINE
    flat = enu_flat(lap)
    low, high = flat.min(0), flat.max(0)
    scale = big * .78 / (high - low).max()

    def px(xz):
        return ((enu_flat(xz) - (low + high) / 2) * (1, -1)) * scale + (big / 2, big * .43)

    im = Image.new('RGBA', (big, big), RED)
    d = ImageDraw.Draw(im)
    chequers(d, 0, big, big * .84, big / 16, WHITE)
    d.rectangle((0, big * .965, big, big), fill=RED)
    stroke(d, px(lap), big * .06, WHITE)
    across = np.array([-ahead[1], ahead[0]])
    reach = big * .06 / scale
    d.line([tuple(px(at + across * reach)), tuple(px(at - across * reach))], fill=DARK, width=round(big * .035))
    tile = Image.new('L', (big, big), 0)
    ImageDraw.Draw(tile).rounded_rectangle((0, 0, big - 1, big - 1), big * CORNER, fill=255)
    im.putalpha(tile)
    return im.resize((side, side), Image.Resampling.LANCZOS)


def logo(width):
    """The tile and the name beside it on a white plate, width pixels across."""
    height = round(width * .235)
    plate = Image.new('RGBA', (width * FINE, height * FINE), WHITE[:3] + (0,))
    ImageDraw.Draw(plate).rounded_rectangle((0, 0, width * FINE - 1, height * FINE - 1), height * FINE * CORNER, fill=WHITE)
    im = plate.resize((width, height), Image.Resampling.LANCZOS)
    im.alpha_composite(icon(height), (0, 0))
    left = height + round(height * .18)
    wide = width - left - round(height * .18)
    name, under = words('GUAPORÉ', 100, RED), words('KARTODROME', 100, DARK)
    name = name.resize((wide, round(name.height * wide / name.width)), Image.Resampling.LANCZOS)
    under = under.resize((wide, round(under.height * wide / under.width)), Image.Resampling.LANCZOS)
    gap = round(height * .07)
    top = (height - name.height - gap - under.height) // 2
    im.alpha_composite(name, (left, top))
    im.alpha_composite(under, (left, top + name.height + gap))
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, im in (('icon.png', icon(256)), ('logo.png', logo(600))):
        im.save(os.path.join(OUT, name))
        print('wrote', os.path.join(OUT, name), im.size)


if __name__ == '__main__':
    main()
