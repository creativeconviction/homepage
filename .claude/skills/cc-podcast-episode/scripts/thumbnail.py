"""YouTube thumbnail / video cover in the CC layout: the guest's site photo (already in its
color filter) as a centered square on CC paper, with the site's grain over everything.
Matches the Kelin cover: 1280x720, 576 px square, 72 px top and bottom.
Usage: thumbnail.py PHOTO GRAIN_PNG OUT.png [--scale 2]"""
import sys
import numpy as np
from PIL import Image

photo, grain_path, out = sys.argv[1:4]
k = int(sys.argv[sys.argv.index("--scale") + 1]) if "--scale" in sys.argv else 1
W, H, SQ = 1280 * k, 720 * k, 576 * k
PAPER = (241, 239, 234)                       # --cc-paper #F1EFEA
GRAIN_OPACITY = 0.22                          # grain multiplied in at 22%, as on the Kelin cover

canvas = Image.new("RGB", (W, H), PAPER)
im = Image.open(photo).convert("RGB")
s = min(im.size); im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
canvas.paste(im.resize((SQ, SQ), Image.LANCZOS), ((W - SQ) // 2, (H - SQ) // 2))

g = Image.open(grain_path).convert("L")
tile = Image.new("L", (W, H))
for y in range(0, H, g.height):
    for x in range(0, W, g.width):
        tile.paste(g, (x, y))
gm = np.asarray(tile, np.float32)[..., None] / 255
a = np.asarray(canvas, np.float32) * (1 - GRAIN_OPACITY * (1 - gm))
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out)
print(out)
