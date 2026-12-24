"""docs/social_preview.jpg, the repository's picture on GitHub (1280 x 640), from a picture of the track:

    python tools/social_preview.py [<picture>] [--x 0.5]

The picture (docs/renders/1-overview.jpg where none is named) scaled to cover 1280 x 640 and cut to it (--x: where across
it the cut lies, 0 its left edge, 1 its right), darkening at the foot, with the track's logo (tools/brand.py) over its
lower left. Upload it to GitHub after (Settings, Social preview)."""
import argparse
import os

from PIL import Image

from brand import ROOT, logo

SIZE = (1280, 640)                  # GitHub's social preview size


def social_preview(picture, x=0.5):
    w, h = SIZE
    shot = Image.open(picture).convert('RGB')
    scale = max(w / shot.width, h / shot.height)
    shot = shot.resize((round(shot.width * scale), round(shot.height * scale)), Image.Resampling.LANCZOS)
    left, top = round((shot.width - w) * x), (shot.height - h) // 2
    im = shot.crop((left, top, left + w, top + h)).convert('RGBA')
    shade = Image.new('RGBA', (w, h // 2), (16, 20, 30, 255))
    shade.putalpha(Image.linear_gradient('L').resize((w, h // 2)).point(lambda a: int(a * 0.6)))
    im.alpha_composite(shade, (0, h - h // 2))
    badge = logo(620)
    im.alpha_composite(badge, (55, h - 50 - badge.height))
    out = os.path.join(ROOT, 'docs', 'social_preview.jpg')
    im.convert('RGB').save(out, quality=90)
    print('wrote', out)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('picture', nargs='?', default=os.path.join(ROOT, 'docs', 'renders', '1-overview.jpg'))
    p.add_argument('--x', type=float, default=0.5, help='where across the picture the cut lies (0 to 1)')
    a = p.parse_args()
    social_preview(a.picture, a.x)
