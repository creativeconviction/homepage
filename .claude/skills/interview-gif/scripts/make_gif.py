"""Interview GIF in the Creative Conviction style (first used for Kelin Carolyn Zhang):
a square, fast photo flip on the site's grainy paper. Each photo sits borderless with the
website's colored index tabs down its right edge (the tab for the current photo sticks out)
and a small gray caption underneath.

Usage:
  python make_gif.py photos.json OUT_DIR NAME [--size 800] [--fps 15] [--hold 8]

photos.json: [{"image": "path/to/photo.jpg", "caption": "Kelin in her Williamsburg studio"}, ...]
(image paths are relative to photos.json). Writes OUT_DIR/NAME.gif, NAME.mp4, NAME_sheet.png."""
import argparse, json, os, shutil, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); ASSETS = os.path.join(HERE, "..", "assets")
PAPER, CAPTION_INK = "#F1EFEA", "#6E6A63"               # site --bg and --ink-3
GRAIN_OPACITY = 0.22                                     # same as html::after in assets/topline.css
# Website index tabs, top to bottom: (tab, divider below it)
TABS = [("#99cbe7", "#836eaa"), ("#e775ab", "#e2682b"), ("#f6cd42", "#507721"), ("#478bdf", "#45543f"),
        ("#e0954a", "#4b6618"), ("#3eb068", "#2f6c63"), ("#b097df", "#a1353e"), ("#e15c47", None)]

ap = argparse.ArgumentParser()
ap.add_argument("spec"); ap.add_argument("out_dir"); ap.add_argument("name")
ap.add_argument("--size", type=int, default=800); ap.add_argument("--fps", type=int, default=15)
ap.add_argument("--hold", type=int, default=8, help="frames per photo (8 at 15 fps = about half a second)")
a = ap.parse_args()

K = 2                                                    # render at 2x, downsample for crisp type
W = a.size * K; u = a.size / 800                         # layout scales with output size
BOX_W, BOX_H = 560 * u * K, 610 * u * K                  # max photo size
TAB_W, POKE, GAP, CAP = 22 * u * K, 9 * u * K, 14 * u * K, round(13 * u * K)
font = ImageFont.truetype(os.path.join(ASSETS, "Inter.woff2"), CAP)
grain_src = os.path.join(ASSETS, "grain.png")
G = np.array(Image.open(grain_src).convert("L").resize((256 * K, 256 * K), Image.BICUBIC), np.float32) / 255
spec_dir = os.path.dirname(os.path.abspath(a.spec)); shots = json.load(open(a.spec))

def grained(img, off):
    """Multiply the site's grain over the whole frame, photo included, as the site does."""
    x = np.asarray(img, np.float32) / 255; h, w = x.shape[:2]
    g = np.roll(np.roll(G, off, 0), off * 3, 1)
    g = np.tile(g, (h // g.shape[0] + 1, w // g.shape[1] + 1))[:h, :w, None]
    return Image.fromarray((x * (1 - GRAIN_OPACITY + GRAIN_OPACITY * g) * 255).clip(0, 255).astype(np.uint8))

def fit_caption(d, text, width):
    if d.textlength(text, font=font) <= width: return text
    while text and d.textlength(text + "…", font=font) > width: text = text[:-1]
    return text.rstrip() + "…"

tmp = tempfile.mkdtemp(); n = 0; firsts = []
for i, shot in enumerate(shots):
    im = Image.open(os.path.join(spec_dir, shot["image"])).convert("RGB")
    s = min(BOX_W / im.width, BOX_H / im.height)
    pw, ph = round(im.width * s), round(im.height * s); im = im.resize((pw, ph), Image.LANCZOS)
    cap_h = GAP + CAP + 4 * u * K
    x0 = round((W - pw - TAB_W) / 2); y0 = round((W - ph - cap_h) / 2)
    c = Image.new("RGB", (W, W), PAPER); d = ImageDraw.Draw(c)
    unit = ph / (8 * 148 + 7 * 40); y = y0; tx = x0 + pw          # tabs span the photo height
    for k, (tab, divider) in enumerate(TABS):
        h = 148 * unit; on = k == i % len(TABS)
        box = [tx - 8 * K, round(y), tx + TAB_W + (POKE if on else 0), round(y + h)]
        (d.rounded_rectangle(box, radius=6 * u * K, fill=tab) if on else d.rectangle(box, fill=tab)); y += h
        if divider:
            d.rectangle([tx - 8 * K, round(y), tx + TAB_W, round(y + 40 * unit)], fill=divider); y += 40 * unit
    c.paste(im, (x0, y0))
    cap = shot.get("caption", "")
    if cap: d.text((x0, y0 + ph + GAP), fit_caption(d, cap, pw + TAB_W), font=font, fill=CAPTION_INK)
    frame = grained(c, i * 37).resize((a.size, a.size), Image.LANCZOS)
    firsts.append(frame)
    for _ in range(a.hold): frame.save(f"{tmp}/{n:05d}.png"); n += 1

os.makedirs(a.out_dir, exist_ok=True); base = os.path.join(a.out_dir, a.name)
ff = lambda *args: subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)
ff("-framerate", str(a.fps), "-i", f"{tmp}/%05d.png", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
   "-movflags", "+faststart", base + ".mp4")
ff("-framerate", str(a.fps), "-i", f"{tmp}/%05d.png", "-vf",
   "split[a][b];[a]palettegen=max_colors=256:stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle",
   "-loop", "0", base + ".gif")
cols = min(5, len(firsts)); rows = -(-len(firsts) // cols); t = a.size // 2
sheet = Image.new("RGB", (cols * t, rows * t), "white")
for j, f in enumerate(firsts): sheet.paste(f.resize((t, t)), ((j % cols) * t, (j // cols) * t))
sheet.save(base + "_sheet.png"); shutil.rmtree(tmp)
print(f"{len(shots)} photos, {n / a.fps:.1f}s -> {base}.gif ({os.path.getsize(base + '.gif') / 1e6:.1f} MB), {base}.mp4, {base}_sheet.png")
