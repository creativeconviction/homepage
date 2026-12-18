"""YouTube thumbnail / video cover in the CC layout: the guest's site photo (already in its
color filter) as a centered square on CC paper, with the site's grain over everything.
Matches the Kelin cover: 16:9, the square 80% of the height, centered.
Usage: thumbnail.py PHOTO GRAIN_PNG OUT [--scale 2] [--strength 1.0] [--bar R,G,B]
  --strength  how strongly the grain is multiplied in: 0.22 for the old grain.png, 1.0 for the site's
              baked paper tile (assets/home/paper.png), as in the video (plan video.grain_strength)
  --bar       draw the video's side bar down the right edge, with the guest's colour in pink's place
  OUT ending in .jpg is saved at quality 92 (YouTube takes thumbnails up to 2 MB)"""
import os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import frames as F

photo, grain_path, out = sys.argv[1:4]
arg = lambda n, d: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
k = float(arg("--scale", 1))
W, H = round(1280 * k), round(720 * k)
SQ = round(H * 0.8)
strength = float(arg("--strength", 0.22))
bar = arg("--bar", None)

canvas = Image.new("RGB", (W, H), F.PAPER)
im = Image.open(photo).convert("RGB")
s = min(im.size); im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
canvas.paste(im.resize((SQ, SQ), Image.LANCZOS), ((W - SQ) // 2, (H - SQ) // 2))
a = np.asarray(canvas, np.float32).copy()
if bar:
    F.set_bar([int(x) for x in bar.split(",")])
    bw = round(F.BAR_W * H / F.H)
    a[:, W - bw:] = F.bar_paint([0] * 8, h=H, w=bw)[0]
g = Image.open(grain_path).convert("L")
tile = Image.new("L", (W, H))
for y in range(0, H, g.height):
    for x in range(0, W, g.width):
        tile.paste(g, (x, y))
gm = np.asarray(tile, np.float32)[..., None] / 255
a = a * (1 - strength * (1 - gm))
img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
img.save(out, quality=92) if out.lower().endswith((".jpg", ".jpeg")) else img.save(out)
print(out)
