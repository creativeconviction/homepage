"""The episode's animated intro, played over the theme music while nobody is talking (her notes, Dec 14):
  1. the Creative Conviction wordmark assembles from scattered letters, exactly like the first load of
     creativeconviction.ai (assets/opening.js + opening.css): each letter starts at a random spot, angle and
     size and springs home over .95 s on cubic-bezier(.2,1.25,.3,1), delay rand*220ms + i*16ms, all 1.7x slower (SLOW);
     no tagline under it
  2. the guest's square photo appears centred, then slides left
  3. the guest's name is typed out, letter by letter, with a caret
  4. the article title is written by hand in one stroke: a round pen travels each letter's centre line
     (no outline, no fill)
  5. after the hosts' intro, right before the first question, a folder in the guest's colour is pulled in by its tab until it covers the
     screen, then the blue fades back to the paper for the first question. Flat colour, no outline, no shadow.
Intro(...).frame(t) -> PIL image for t seconds after the theme starts; Intro.length is when it ends."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import frames as F

W, H = F.W, F.H
INK2 = (51, 48, 44)

def bezier(x1, y1, x2, y2):
    def f(x):
        if x <= 0: return 0.0
        if x >= 1: return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(30):
            t = (lo + hi) / 2
            bx = 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t ** 2 * x2 + t ** 3
            if bx < x: lo = t
            else: hi = t
        t = (lo + hi) / 2
        return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t ** 2 * y2 + t ** 3
    return f
SPRING, EASE, INOUT, OUT = bezier(.2, 1.25, .3, 1), bezier(.25, .1, .25, 1), bezier(.65, 0, .35, 1), bezier(.2, .7, .2, 1)
clip = lambda x: max(0.0, min(1.0, x))

def over(base, sprite, x, y, alpha=1.0):
    """Alpha-composite an RGBA sprite at (x, y) with extra opacity."""
    if alpha <= 0: return
    if alpha < 1:
        a = sprite.getchannel("A").point(lambda v: int(v * alpha)); sprite = sprite.copy(); sprite.putalpha(a)
    base.alpha_composite(sprite, (int(round(x)), int(round(y))))

SLOW = 1.7        # her note: the title comes together more slowly than on the site

class Wordmark:
    SIZE, TAG = 240, 30
    def __init__(self, seed=7):
        rnd = random.Random(seed); d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        f, ft = F.SERIF(self.SIZE), F.SERIF(self.TAG)
        lines = [("Creative", F.INK), ("Conviction", F.PINK)]
        lh = self.SIZE * .88; ls = -.035 * self.SIZE
        tag = ["A platform sparking conversations around", "creativity, capital, and AI."]
        block = 2 * lh
        y0 = (H - block) / 2
        self.chars = []; i = 0
        for k, (txt, col) in enumerate(lines):
            adv = [d.textlength(c, font=f) + ls for c in txt]; x = (W - (sum(adv) - ls)) / 2
            for c, a in zip(txt, adv):
                bb = f.getbbox(c); pad = 30
                sp = Image.new("RGBA", (int(bb[2] - bb[0]) + 2 * pad, int(self.SIZE * 1.3) + 2 * pad), (0, 0, 0, 0))
                ImageDraw.Draw(sp).text((pad - bb[0], pad), c, font=f, fill=col + (255,))
                hx, hy = x + bb[0] - pad, y0 + k * lh - pad - self.SIZE * .12
                start = ((rnd.random() - .5) * W * .9, (rnd.random() - .5) * H * .8, (rnd.random() - .5) * 80, .4 + rnd.random() * 1.3)
                self.chars.append(dict(sp=sp, x=hx, y=hy, start=start, dl=(rnd.random() * 220 + i * 16) * SLOW / 1000))
                x += a; i += 1
        self.tag = Image.new("RGBA", (W, int(2 * self.TAG * 1.3) + 20), (0, 0, 0, 0)); dt = ImageDraw.Draw(self.tag)
        for k, ln in enumerate(tag):
            dt.text(((W - dt.textlength(ln, font=ft)) / 2, k * self.TAG * 1.3), ln, font=ft, fill=INK2 + (255,))
        self.tag_y = y0 + 2 * lh + 40
    def draw(self, im, t, fade=1.0):
        for c in self.chars:
            u = clip((t - c["dl"]) / (.95 * SLOW)); p = SPRING(u); o = EASE(clip((t - c["dl"]) / (.35 * SLOW))) * fade
            if o <= 0: continue
            dx, dy, rot, sc = c["start"]
            dx, dy, rot, sc = dx * (1 - p), dy * (1 - p), rot * (1 - p), sc + (1 - sc) * p
            sp = c["sp"]
            if abs(sc - 1) > .002 or abs(rot) > .05:
                sp = sp.resize((max(1, int(sp.width * sc)), max(1, int(sp.height * sc))), Image.BICUBIC).rotate(-rot, Image.BICUBIC, expand=True)
            cx, cy = c["x"] + c["sp"].width / 2 + dx, c["y"] + c["sp"].height / 2 + dy
            over(im, sp, cx - sp.width / 2, cy - sp.height / 2, o)
        # (the site's tagline is left out: her note, Dec 14)

def _thin(m):
    """Zhang-Suen thinning of a boolean mask (numpy only): the centre line of each letter."""
    m = m.copy().astype(np.uint8)
    while True:
        changed = False
        for step in (0, 1):
            P = np.pad(m, 1)
            n = [P[:-2, 1:-1], P[:-2, 2:], P[1:-1, 2:], P[2:, 2:], P[2:, 1:-1], P[2:, :-2], P[1:-1, :-2], P[:-2, :-2]]
            B = sum(x.astype(np.int32) for x in n)
            A = sum(((n[k] == 0) & (n[(k + 1) % 8] == 1)).astype(np.int32) for k in range(8))
            if step == 0: c = (n[0] * n[2] * n[4] == 0) & (n[2] * n[4] * n[6] == 0)
            else: c = (n[0] * n[2] * n[6] == 0) & (n[0] * n[4] * n[6] == 0)
            kill = (m == 1) & (B >= 2) & (B <= 6) & (A == 1) & c
            if kill.any(): m[kill] = 0; changed = True
        if not changed: return m.astype(bool)

class Handwriting:
    """Writes text the way a pen would, in one stroke (her note, Dec 14): a round nib travels along the centre
    line of each letter, left to right, and the letter appears only where the nib has been. No outline, no fill."""
    def __init__(self, text, font_path, size, x, y, color, scale=2):
        self.S = scale; f2 = F.ImageFont.truetype(font_path, size * scale)
        full = Image.new("L", (W * scale, H * scale), 0); ImageDraw.Draw(full).text((x * scale, y * scale), text, font=f2, fill=255)
        bb = full.getbbox(); pad = 12 * scale
        self.box = (bb[0] // scale - 12, bb[1] // scale - 12, bb[2] // scale + 12, bb[3] // scale + 12)
        X0, Y0 = self.box[0] * scale, self.box[1] * scale
        self.mask = full.crop((X0, Y0, self.box[2] * scale, self.box[3] * scale))
        m = np.asarray(self.mask) > 110
        sk = _thin(m); ys, xs = np.nonzero(sk)
        # stroke order: letter by letter (connected pieces sorted by their left edge), each traced from its leftmost
        # end by always stepping to the nearest unvisited centre-line point
        pts = list(zip(xs.tolist(), ys.tolist())); left = set(pts)
        comp = []
        while left:
            st = [min(left)]; seen = {st[0]}; left.discard(st[0])
            while st:
                cx, cy = st.pop()
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        q = (cx + dx, cy + dy)
                        if q in left: left.discard(q); seen.add(q); st.append(q)
            comp.append(seen)
        comp.sort(key=lambda c: min(p[0] for p in c))
        order = []
        for c in comp:
            rest = set(c); cur = min(rest, key=lambda p: (p[0], -p[1]))
            while rest:
                rest.discard(cur); order.append(cur)
                nb = [(cur[0] + dx, cur[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (cur[0] + dx, cur[1] + dy) in rest]
                if nb: cur = nb[0] if len(nb) == 1 else min(nb, key=lambda p: abs(p[0] - cur[0]) + abs(p[1] - cur[1]))
                elif rest:
                    arr = np.array(list(rest)); k = int(np.argmin(np.abs(arr[:, 0] - cur[0]) + np.abs(arr[:, 1] - cur[1])))
                    cur = tuple(arr[k])
        self.order = np.array(order); self.r = int(round(size * .11 * scale)) | 1
        self.color = color
    def draw(self, im, p):
        if p <= 0: return
        S = self.S; n = int(len(self.order) * min(p, 1.0))
        if p >= 1: reveal = self.mask
        else:
            dots = Image.new("L", self.mask.size, 0); px = dots.load()
            for x, y in self.order[:n]: px[int(x), int(y)] = 255
            nib = dots.filter(ImageFilter.MaxFilter(2 * self.r + 1))
            reveal = Image.fromarray(np.minimum(np.asarray(nib), np.asarray(self.mask)))
        a = reveal.resize((self.box[2] - self.box[0], self.box[3] - self.box[1]), Image.LANCZOS)
        sp = Image.new("RGBA", a.size, self.color + (0,)); sp.putalpha(a)
        im.alpha_composite(sp, self.box[:2])

class Folder:
    def __init__(self, color, edge):
        self.color, self.edge = color, edge
        tab_w, bw, bh = 130, W + 120, H + 120
        sp = Image.new("RGBA", (tab_w + bw + 60, bh + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(sp)
        oy = 30; ox = 30
        body = (ox + tab_w - 20, oy, ox + tab_w + bw, oy + bh)
        tab = (ox, oy + 190, ox + tab_w + 30, oy + 560)
        # her note: no outline and no shadow, just the flat colour
        for r in (tab, body): d.rounded_rectangle(r, 34, fill=color + (255,))
        d.rectangle((body[0], tab[1] + 40, body[0] + 40, tab[3] - 40), fill=color + (255,))   # tab joins the body
        self.sprite = sp
        self.body_left = body[0]          # x of the body's left edge inside the sprite
        self.tab_left = tab[0]
    def draw(self, im, u):
        """u: 0 -> only off screen, 1 -> body covers the screen."""
        peek = OUT(clip(u / .32))                  # the tab peeks in from the right
        pull = INOUT(clip((u - .38) / .62))        # then the whole folder is pulled across
        x_peek = W - (self.body_left - self.tab_left) - 10
        x = (W + 20 - self.tab_left) + (x_peek - (W + 20 - self.tab_left)) * peek
        x_end = -self.body_left - 40
        x = x + (x_end - x) * pull
        im.alpha_composite(self.sprite, (int(x), -60))

class Intro:
    def __init__(self, photo, guest, title, grain_png, blue, blue_edge, speed=1.0):
        # speed > 1 plays the wordmark and guest card faster, hold included (Thais: 1.5, her note Dec 15)
        self.speed = float(speed)
        self.G = grain_png; self.wm = Wordmark()
        p = Image.open(photo).convert("RGB"); s = min(p.size)
        self.photo = p.crop(((p.width - s) // 2, (p.height - s) // 2, (p.width + s) // 2, (p.height + s) // 2)).resize((720, 720), Image.LANCZOS).convert("RGBA")
        self.guest, self.title = guest, title
        self.name_font = F.SERIF(80)
        d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
        self.X, self.y_name = 1010, 430
        self.hw = Handwriting(title, F.os.path.join(F.FONTS, "EBGaramond-Italic[wght].ttf"), 60, self.X, self.y_name + 96 + 6, F.INK)
        self.folder = Folder(blue, blue_edge); self.blue = blue
        # beats, in seconds from the theme's start
        self.t_wm_out = 3.9                       # the wordmark holds, then fades over .9 s
        self.t_photo, self.t_shift, self.t_name = 4.75, 5.95, 6.9
        self.cps = .065; self.t_title = self.t_name + len(guest) * self.cps + .45
        self.d_title = 2.4
        # the title then holds; the animation sits so that it ends 5.4 s after the title is written,
        # which is where the theme ends (her approved timing)
        self.length = (self.t_title + self.d_title + 5.4) / self.speed
        # the folder plays on its own, after the hosts' intro, right before the first question (her pick)
        self.d_folder, self.folder_hold, self.folder_fade = 1.35, .2, .6
        self.folder_length = self.d_folder + self.folder_hold + self.folder_fade
    def frame(self, t):
        t = t * self.speed
        im = Image.new("RGBA", (W, H), F.PAPER + (255,))
        if t < self.t_wm_out + .95:
            self.wm.draw(im, t, fade=1 - EASE(clip((t - self.t_wm_out) / .9)))
        if t >= self.t_photo:
            a = EASE(clip((t - self.t_photo) / .5)); sc = .97 + .03 * OUT(clip((t - self.t_photo) / .6))
            sh = INOUT(clip((t - self.t_shift) / .85))
            x = (W - 720) / 2 + (170 - (W - 720) / 2) * sh
            ph = self.photo if sc > .999 else self.photo.resize((int(720 * sc), int(720 * sc)), Image.BICUBIC)
            over(im, ph, x + (720 - ph.width) / 2, 180 + (720 - ph.height) / 2, a)
            d = ImageDraw.Draw(im)
            n = int(clip((t - self.t_name) / (len(self.guest) * self.cps)) * len(self.guest)) if t >= self.t_name else 0
            if t >= self.t_name - .3:
                typed = self.guest[:n]
                d.text((self.X, self.y_name), typed, font=self.name_font, fill=F.INK)
                caret_on = (t < self.t_title + .2) and (n < len(self.guest) or int((t - self.t_name) * 2.4) % 2 == 0)
                if caret_on:
                    cx = self.X + d.textlength(typed, font=self.name_font) + 6
                    d.rectangle((cx, self.y_name + 14, cx + 4, self.y_name + 96), fill=F.INK)
            self.hw.draw(im, EASE(clip((t - self.t_title) / self.d_title)) if False else clip((t - self.t_title) / self.d_title))
        return F.finish(im.convert("RGB"), self.G)

    def folder_frame(self, t, base):
        """The folder, pulled in over the screen before it (base, an RGB frame that already has grain),
        until it covers the screen; then its colour fades to the paper."""
        if t < self.d_folder + self.folder_hold:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            self.folder.draw(layer, clip(t / self.d_folder))
            paper = Image.new("RGBA", (W, H), F.PAPER + (255,)); paper.alpha_composite(layer)
            return Image.composite(F.finish(paper.convert("RGB"), self.G), base.convert("RGB"), layer.split()[3])
        k = EASE(clip((t - self.d_folder - self.folder_hold) / self.folder_fade))
        col = tuple(round(self.blue[i] + (F.PAPER[i] - self.blue[i]) * k) for i in range(3))
        return F.finish(Image.new("RGB", (W, H), col), self.G)
