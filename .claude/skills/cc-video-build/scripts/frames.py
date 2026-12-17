"""Frame drawing for the CC episode video, matching the latest Kelin YouTube video (v2):
1920x1080 paper #F1EFEA with the site grain at ~22%, full-screen spoken words in EB Garamond
80 px (line height 1.2, left margin 170 px, up to 6 lines), hosts in pink #F37DB6, guest in
ink #161514, karaoke reveal (unspoken words at 36% strength), wordmark bottom right, no names."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")
W, H = 1920, 1080
PAPER, INK, PINK, INK3 = (241, 239, 234), (22, 21, 20), (243, 125, 182), (110, 106, 99)
SIZE, LH, LEFT, MAXL = 80, 96, 170, 6
TEXT_W = W - 2 * LEFT

def _f(name, size): return ImageFont.truetype(os.path.join(FONTS, name), size)
SERIF = lambda s: _f("EBGaramond[wght].ttf", s)
ITAL = lambda s: _f("EBGaramond-Italic[wght].ttf", s)
SANS = lambda s: _f("Inter-Regular.otf", s)

def mix(c, a): return tuple(round(PAPER[i] + (c[i] - PAPER[i]) * a) for i in range(3))

_grain = {}
GRAIN_STRENGTH = 0.22   # the old grain.png at 22%; the site's paper tile (assets/home/paper.png) is baked at full strength: 1.0
def grain(path, strength=None):
    strength = GRAIN_STRENGTH if strength is None else strength
    if path not in _grain:
        g = Image.open(path).convert("L"); t = Image.new("L", (W, H))
        for y in range(0, H, g.height):
            for x in range(0, W, g.width): t.paste(g, (x, y))
        _grain[path] = 1 - strength * (1 - np.asarray(t, np.float32)[..., None] / 255)
    return _grain[path]

def finish(im, grain_png):
    a = np.asarray(im, np.float32)
    if SIDE_BAR:
        a = a.copy(); a[:, W - BAR_W:] = bar_strip()
    return Image.fromarray(np.clip(a * grain(grain_png), 0, 255).astype(np.uint8))

# The side bar (her note, Dec 17): the cover image's bar, thinner, down the right edge of every frame of the video.
# Eight print colour blocks, each H/8 tall, and each pair of neighbours overlaps by 24/886 of the height in the
# colour the two make multiplied together (the cover's darker bands). Cover order, top to bottom: light blue, pink,
# yellow, blue, orange, green, purple, red; the guest's colour swaps places with pink (second from the top).
# video.py sets SIDE_BAR from plan "video": {"side_bar": true} and calls set_bar(guest_color).
SIDE_BAR, BAR_W, BAR_OV = False, 18, 24 / 886
LIGHTBLUE, PINK_P, YELLOW, BLUE, ORANGE, GREEN, PURPLE, RED = (159, 211, 242), (243, 125, 182), (246, 222, 61), \
    (74, 143, 231), (243, 155, 71), (67, 184, 110), (185, 154, 232), (239, 91, 62)
BAR = [LIGHTBLUE, PINK_P, YELLOW, BLUE, ORANGE, GREEN, PURPLE, RED]
BAR_GUEST = 1
_bar_cache = {}
def set_bar(guest_color):
    """The guest's colour takes pink's place (second) and pink takes the guest's."""
    global BAR
    g = tuple(guest_color); cols = [LIGHTBLUE, PINK_P, YELLOW, BLUE, ORANGE, GREEN, PURPLE, RED]
    gi = min(range(8), key=lambda i: sum((a - b) ** 2 for a, b in zip(cols[i], g)))
    cols[gi], cols[BAR_GUEST] = cols[BAR_GUEST], g
    BAR = cols; _bar_cache.clear()
def bar_spans(h=None):
    """[(y0, y1, colour)] for each block, overlaps included (the blocks are taller than h/8 and overlap)."""
    h = h or H; n = len(BAR); ov = h * BAR_OV
    return [(max(0, round(i * h / n - ov / 2)), min(h, round((i + 1) * h / n + ov / 2)), c) for i, c in enumerate(BAR)]
def bar_paint(lefts, h=None, w=None, r=0.0):
    """Paint the blocks multiplied together. lefts[i]: x where block i starts (it runs to the right edge).
    Returns (rgb float array h x w x 3, alpha mask h x w). r: corner radius for blocks pulled out past the bar."""
    h, w = h or H, w or W
    rgb = np.ones((h, w, 3), np.float32); alpha = np.zeros((h, w), np.float32)
    for (y0, y1, c), x in zip(bar_spans(h), lefts):
        x = int(round(x))
        if x >= w: continue
        m = Image.new("L", (w - max(x, 0) + 80, y1 - y0), 0)
        rr = int(min(r, (w - BAR_W - x) / 2, (y1 - y0) / 2)) if x < w - BAR_W else 0
        ImageDraw.Draw(m).rounded_rectangle((x - max(x, 0), 0, m.width + 40, m.height - 1), rr, fill=255)
        mk = np.asarray(m, np.float32)[:, :w - max(x, 0)] / 255
        col = np.array(c, np.float32) / 255
        sl = rgb[y0:y1, max(x, 0):]
        sl *= 1 - mk[..., None] * (1 - col)
        alpha[y0:y1, max(x, 0):] = np.maximum(alpha[y0:y1, max(x, 0):], mk)
    return rgb * 255, alpha
def bar_strip():
    if "s" not in _bar_cache:
        rgb, _ = bar_paint([0] * len(BAR), w=BAR_W); _bar_cache["s"] = rgb
    return _bar_cache["s"]

def wordmark(d, size=34, right=W - 72, bottom=H - 72):
    a, b = SERIF(size), ITAL(size)
    w1, w2 = d.textlength("Creative ", font=a), d.textlength("Conviction", font=b)
    x = right - w1 - w2; y = bottom - size
    d.text((x, y), "Creative ", font=a, fill=INK); d.text((x + w1, y), "Conviction", font=b, fill=PINK)

# The site's eight print colours, top to bottom, as the thin stripe down the About page's right edge.
# Her note, Dec 17: on every screen where the words run with the audio. video.py sets EDGE_STRIPE from
# plan "video": {"edge_stripe": true}.
PRINT = [(243, 125, 182), (246, 222, 61), (74, 143, 231), (243, 155, 71), (67, 184, 110), (185, 154, 232), (239, 91, 62), (159, 211, 242)]
EDGE_STRIPE, STRIPE_W = False, 16
def edge_stripe(d, w=None):
    w = w or STRIPE_W
    for i, c in enumerate(PRINT):
        d.rectangle((W - w, round(i * H / 8), W - 1, round((i + 1) * H / 8) - 1), fill=c)

def layout(words, font=None, left=LEFT, width=TEXT_W):
    """Place words into lines. Returns [(x, line, text)] per word and the number of lines."""
    f = font or SERIF(SIZE); d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    sp = d.textlength(" ", font=f); x, line, pos = left, 0, []
    for w in words:
        tw = d.textlength(w, font=f)
        if x > left and x + tw > left + width: line += 1; x = left
        pos.append((x, line, w)); x += tw + sp
    return pos, line + 1

def fits(words): return layout(words)[1] <= MAXL

class Page:
    """One page of words. frame(k) = image with the first k words spoken."""
    def __init__(self, words, color, grain_png, italic=False, photo=None, trim=0):
        """photo: a cold-open spread, like the article's: film photo left, quote right."""
        size, lh, left, width = (SIZE, LH, LEFT, TEXT_W) if not photo else (60, 76, 1060, 720)
        f = (ITAL if italic else SERIF)(size)
        pos, n = layout(words, f, left, width)
        top = (H - n * lh) // 2 - 20
        dim, full = Image.new("RGB", (W, H), PAPER), Image.new("RGB", (W, H), PAPER)
        self.anim = None
        if photo:   # her note, Dec 14: the photo is blown up to fill the left half, edge to edge, like the first Kelin video
            PW = 960
            def fill(p):
                p = p.convert("RGB")
                if trim: p = p.crop((trim, trim, p.width - trim, p.height - trim))
                s = max(PW / p.width, H / p.height)
                p = p.resize((round(p.width * s), round(p.height * s)), Image.LANCZOS)
                return p.crop(((p.width - PW) // 2, (p.height - H) // 2, (p.width - PW) // 2 + PW, (p.height - H) // 2 + H))
            src = Image.open(photo)
            if getattr(src, "n_frames", 1) > 1:
                # an animated GIF plays in the left half, looping (her note, Dec 15: the Brazil cities GIF)
                fr, ends, t = [], [], 0.0
                for i in range(src.n_frames):
                    src.seek(i); fr.append(fill(src.copy())); t += (src.info.get("duration") or 100) / 1000; ends.append(t)
                self.anim = (fr, ends)
                p = fr[0]
            else:
                p = fill(src)
            for im in (dim, full): im.paste(p, (0, 0))
        dd, df = ImageDraw.Draw(dim), ImageDraw.Draw(full)
        LH_ = lh
        self.boxes = []
        for x, ln, w in pos:
            y = top + ln * LH_
            dd.text((x, y), w, font=f, fill=mix(color, 0.36)); df.text((x, y), w, font=f, fill=color)
            self.boxes.append((int(x) - 2, y - 8, int(x + df.textlength(w, font=f)) + 4, y + LH_))
        for d in (dd, df):
            wordmark(d)
            if EDGE_STRIPE and not SIDE_BAR: edge_stripe(d)
        self.dim, self.full, self.grain_png = dim, full, grain_png
    def gif_index(self, t):
        fr, ends = self.anim; t = t % ends[-1]
        for i, e in enumerate(ends):
            if t < e: return i
        return len(fr) - 1
    def gif_changes(self, t0, t1):
        """times (seconds from the page's start) in [t0, t1) where the GIF moves to its next frame"""
        if not self.anim: return []
        ends = self.anim[1]; L = ends[-1]; out = []; base = (t0 // L) * L
        while base < t1:
            out += [base + e for e in ends if t0 < base + e < t1]; base += L
        return out
    def frame(self, k, gi=None):
        im = self.dim.copy()
        if self.anim and gi is not None: im.paste(self.anim[0][gi], (0, 0))
        for b in self.boxes[:k]: im.paste(self.full.crop(b), b[:2])
        return finish(im, self.grain_png)

def photo_card(photo, grain_png, caption=None):
    """A photo, contained, centered, with the wordmark (opening slideshow / title)."""
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    p = Image.open(photo).convert("RGB"); s = min(1500 / p.width, 820 / p.height)
    p = p.resize((round(p.width * s), round(p.height * s)), Image.LANCZOS)
    im.paste(p, ((W - p.width) // 2, (H - p.height) // 2 - 30))
    wordmark(d)
    return finish(im, grain_png)

def title_card(cover, guest, title, grain_png):
    """Cover-style square photo left; guest name + article title right."""
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    p = Image.open(cover).convert("RGB"); s = min(p.size)
    p = p.crop(((p.width - s) // 2, (p.height - s) // 2, (p.width + s) // 2, (p.height + s) // 2)).resize((720, 720), Image.LANCZOS)
    im.paste(p, (170, 180))
    X, y = 1010, 430
    for ln in _wrap(d, guest, SERIF(80), 760): d.text((X, y), ln, font=SERIF(80), fill=INK); y += 96
    for ln in _wrap(d, title, ITAL(60), 760): d.text((X, y + 6), ln, font=ITAL(60), fill=INK); y += 72
    wordmark(d)
    return finish(im, grain_png)

def slot_card(grain_png):
    """Placeholder for the hosts' intro until it's recorded."""
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im); f = ITAL(40); t = "The hosts’ intro goes here"
    d.text(((W - d.textlength(t, font=f)) / 2, H / 2 - 30), t, font=f, fill=INK3)
    return finish(im, grain_png)

def wordmark_card(grain_png):
    return end_card(grain_png, line=None)

def end_card(grain_png, line=None):   # no URL line on the end card (her note, Dec 14)
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    a, b = SERIF(110), ITAL(110)
    w = d.textlength("Creative ", font=a) + d.textlength("Conviction", font=b)
    x = (W - w) / 2
    y0 = 440 if line else 470
    d.text((x, y0), "Creative ", font=a, fill=INK); d.text((x + d.textlength("Creative ", font=a), y0), "Conviction", font=b, fill=PINK)
    if line:
        f = SANS(28); d.text(((W - d.textlength(line, font=f)) / 2, 620), line, font=f, fill=INK3)
    return finish(im, grain_png)

def _wrap(d, text, f, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: lines.append(cur); cur = w
    return lines + ([cur] if cur else [])
