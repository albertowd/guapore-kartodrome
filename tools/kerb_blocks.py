"""The kerbs' picture with its blocks as long as the real ones: python tools/kerb_blocks.py

    source/textures/kerb_ramp.png, kerb_ramp_nm.png     8192 x 512, 15.7 m of kerb: six blocks, blue and white

The editor lays a kerb's picture along it as large as it is across, so the blocks are as long as the picture has them. The
real ones are 2.5 to 4 m long and uneven (measured along every kerb in the satellite picture: a blue and a white together
5 to 8.5 m), so these are BLOCKS metres long. Made from Techspeed Farroupilha's picture in this track's blue, its 1 m
blocks' paint (kerb_ramp_1m.png beside this file, with its normal map) laid on along each block, mixed where two pieces
meet, the concrete under them the same. Run it again when BLOCKS change, then build."""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'source', 'textures')
BLOCKS = (2.9, 2.4, 2.8, 2.3, 3.0, 2.3)         # metres: blue, white, blue, white...
WIDE, HIGH, PAINT = 8192, 512, 317              # pixels: the picture, the rows of it that are painted
BLUES, WHITES = ((20, 490), (1044, 1514)), ((532, 1004), (1556, 2028))     # the 1 m blocks' clean columns, in the old picture
MIX = 90                                        # pixels two pieces are mixed over
ROUGH = 5                                       # pixels a block's edge wanders


def along(pieces, length, start):
    """length columns of paint: the pieces in turn, the next mirrored, mixed over MIX."""
    out, i = None, start
    while out is None or out.shape[1] < length:
        p = pieces[i % len(pieces)]
        p = p[:, ::-1] if i // len(pieces) % 2 else p
        if out is None:
            out = p.copy()
        else:
            w = np.linspace(0, 1, MIX)[None, :, None]
            out = np.hstack([out[:, :-MIX], out[:, -MIX:] * (1 - w) + p[:, :MIX] * w, p[:, MIX:]])
        i += 1
    return out[:, :length]


def main():
    old = np.asarray(Image.open(os.path.join(HERE, 'kerb_ramp_1m.png')).convert('RGB'), float)
    rng = np.random.default_rng(7)
    blue, white = ([old[:PAINT, a:b] for a, b in cols] for cols in (BLUES, WHITES))
    edges = np.round(np.cumsum((0, *BLOCKS)) / sum(BLOCKS) * WIDE).astype(int)
    paint = {0: along(blue, WIDE, 0), 1: along(white, WIDE, 1)}
    # each row's edges wander a little, as a brush leaves them
    wander = np.cumsum(rng.normal(0, 1, (PAINT, len(edges))), 0)
    wander = np.clip(wander - wander.mean(0), -ROUGH, ROUGH)
    wander[:, -1] = wander[:, 0]
    x = np.arange(WIDE)[None, :]
    at = np.zeros((PAINT, WIDE), int)
    for e in range(len(edges)):
        at += x >= edges[e] + wander[:, e:e + 1]
    im = np.tile(old, (1, WIDE // old.shape[1], 1))
    # (a point before the first edge is the last block's, after the last the first's: the picture goes round)
    im[:PAINT] = np.where((at % len(BLOCKS) % 2 == 1)[..., None], paint[0], paint[1])
    Image.fromarray(im.round().astype(np.uint8)).save(os.path.join(OUT, 'kerb_ramp.png'))
    nm = np.asarray(Image.open(os.path.join(HERE, 'kerb_ramp_1m_nm.png')))
    Image.fromarray(np.tile(nm, (1, WIDE // nm.shape[1], 1))).save(os.path.join(OUT, 'kerb_ramp_nm.png'))
    print('blocks', ', '.join(f'{b} m' for b in BLOCKS), 'over', f'{sum(BLOCKS):.1f} m')


if __name__ == '__main__':
    main()
