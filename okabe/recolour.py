"""Turn the red of Strawberry's own logo into the Okabe teal #33D5CA, so this build can be told from the official one.

Usage: python recolour.py <strawberry checkout>
Only the part of a pixel that is redder than its other two channels moves to teal, so highlights, seeds and green leaves stay.
The grey logo (used by the tray icon) gets a muted teal tint. No other picture is touched.
"""
import pathlib
import sys

import numpy as np
from PIL import Image

TEAL = np.array([0x33, 0xD5, 0xCA], float)
root = pathlib.Path(sys.argv[1])


def load(p):
    a = np.asarray(Image.open(p).convert('RGBA')).astype(float)
    return a[..., :3], a[..., 3:]


def save(p, rgb, alpha):
    Image.fromarray(np.concatenate([rgb.clip(0, 255), alpha], -1).round().astype('uint8'), 'RGBA').save(p, optimize=True)


red = [root / 'data/pictures/strawberry.png', root / 'data/pictures/strawberry-faded.png', root / 'dist/unix/strawberry.png']
grey = [root / 'data/pictures/strawberry-grey.png']
for size in ('full', '128x128', '64x64', '48x48', '32x32', '22x22'):
    red.append(root / f'data/icons/{size}/strawberry.png')
    grey.append(root / f'data/icons/{size}/strawberry-grey.png')

for p in red:
    rgb, alpha = load(p)
    excess = (rgb[..., 0] - rgb[..., 1:].max(-1)).clip(0)
    if excess.max() < 40:
        sys.exit(f'{p} has no red to replace')
    out = rgb.copy()
    out[..., 0] -= excess
    out += excess[..., None] / 235 * TEAL
    save(p, out, alpha)

for p in grey:
    rgb, alpha = load(p)
    save(p, rgb * (0.45 + 0.75 * TEAL / 255), alpha)

full = Image.open(root / 'data/icons/full/strawberry.png').convert('RGBA')
full = full.crop(full.getbbox())
side = max(full.size)
square = Image.new('RGBA', (side, side))
square.paste(full, ((side - full.width) // 2, (side - full.height) // 2))
sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
square.save(root / 'dist/windows/strawberry.ico', sizes=[(s, s) for s in sizes])
print(f'recoloured {len(red)} red and {len(grey)} grey pictures and the exe icon')
