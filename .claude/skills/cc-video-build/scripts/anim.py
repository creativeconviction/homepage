"""The episode's animated intro, played over the theme music while nobody is talking (her notes, Dec 14):
  1. the Creative Conviction wordmark assembles from scattered letters, exactly like the first load of
     creativeconviction.ai (assets/opening.js + opening.css): each letter starts at a random spot, angle and
     size and springs home over .95 s on cubic-bezier(.2,1.25,.3,1), delay rand*220ms + i*16ms, all 1.7x slower (SLOW);
     no tagline under it
  2. the guest's square photo appears centred, then slides left
  3. the guest's name is typed out, letter by letter, with a caret
  4. the article title is written by hand in one stroke: a round pen travels each letter's centre line
     (no outline, no fill)
  5. right before the first question, the binder pull: every print colour slides in as a tab, the guest's colour in yellow's
     place, the guest's tab pops out, all the stripes run across until they cover the screen, then it fades back to the paper
     (StripeFolder, Dec 17). Flat colour, no outline, no shadow. folder="classic" keeps the single-colour folder.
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

class TypedWordmark:
    """The wordmark exactly as the homepage intro plays it (index.html, Dec 17; her note: use it instead of the
    scattered letters, ignore the background). "Creative" over "Conviction" in EB Garamond 800, "Conviction" italic
    and without the dots on its i's, capital C's at 1.3x; the bottom line fills the width inside the page padding
    and the top line is .75 of it, centred. It starts small in the middle of the screen (scale min(side*1.6/width, .6),
    side = .36 of the short edge), types in one letter every 100 ms from 500 ms with a caret, then from 2.45 s grows over
    1.2 s on cubic-bezier(.65,0,.2,1) to full size at the top. On the site the letters are paper over the video; here
    they are ink on the paper. Then it holds and fades so the guest card can follow."""
    START, STEP, D0, GROW, PAD, TOP = .5, .1, .35, 1.2, 28, 72
    def __init__(self, color=None, hold=.6, fade=.6):
        self.color = color or F.INK
        lines = [("Creative", F.SERIF, False), ("Conviction", F.ITAL, True)]
        def font(fn, s):
            f = fn(max(1, int(round(s)))); f.set_variation_by_axes([800]); return f
        avail = W - 2 * self.PAD
        def width(txt, fn, s, dotless):
            tot = 0
            for c in txt:
                ch = "\u0131" if dotless and c == "i" else c
                fs = s * 1.3 if c == "C" else s
                tot += font(fn, fs).getlength(ch) - .025 * fs
            return tot
        S = 400 * avail / width("Conviction", F.ITAL, 400, True)
        S = S * avail / width("Conviction", F.ITAL, S, True)
        s1 = .75 * S
        f0 = font(F.SERIF, 100); a, d = f0.font.ascent / 100, f0.font.descent / 100
        base = lambda fs: (.78 - (a + d)) / 2 * fs + a * fs
        # line tops inside the h1 (as the page's CSS lays them out)
        top1, top2 = .2 * s1, 1.1 * s1 - .5 * S + .3 * S
        self.line_top = [0.0, 1.1 * s1 - .5 * S]
        self.line_fs = [s1, S]
        self.h = 1.1 * s1 - .5 * S + 1.2 * S
        x0s = [(avail - width("Creative", F.SERIF, s1, False)) / 2, -.04 * S]
        bases = [top1 + base(s1), top2 + base(S)]
        self.letters = []    # (char, font, x, baseline, pen x after it, line)
        for k, ((txt, fn, dotless), fs, x, b) in enumerate(zip(lines, self.line_fs, x0s, bases)):
            for c in txt:
                ch = "\u0131" if dotless and c == "i" else c
                cs = fs * 1.3 if c == "C" else fs
                f = font(fn, cs); adv = f.getlength(ch) - .025 * cs
                self.letters.append((ch, f, x, b, x + adv, k)); x += adv
        # the full-size sprite, with room around it for overhangs
        self.m = 60
        self.sw, self.sh = int(avail + 2 * self.m), int(self.h + 2 * self.m)
        self.sprites = {}
        self.ws = min(min(W, H) * .36 * 1.6 / avail, .6)
        self.tx, self.ty = (W - avail * self.ws) / 2 - self.PAD, H / 2 - self.TOP - self.h * self.ws / 2
        self.typed = self.START + len(self.letters) * self.STEP + .15
        self.t_docked = self.typed + self.GROW
        self.t_fade, self.d_fade = self.t_docked + hold, fade
        self.length = self.t_fade + fade
    def sprite(self, n):
        if n not in self.sprites:
            im = Image.new("RGBA", (self.sw, self.sh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            for ch, f, x, b, _, _ in self.letters[:n]:
                d.text((x + self.m, b + self.m), ch, font=f, fill=self.color + (255,), anchor="ls")
            self.sprites[n] = im
        return self.sprites[n]
    def draw(self, im, t, fade=None):
        L = len(self.letters)
        if t < self.START: return
        n = min(L, int((t - self.START) / self.STEP) + 1)
        caret = t < self.START + L * self.STEP
        p = INOUT2(clip((t - self.typed) / self.GROW))
        s = self.ws + (1 - self.ws) * p
        tx, ty = self.tx * (1 - p), self.ty * (1 - p)
        o = 1 - EASE(clip((t - self.t_fade) / self.d_fade)) if fade is None else fade
        if o <= 0: return
        sp = self.sprite(n)
        if abs(s - 1) > 1e-4:
            sp = sp.resize((max(1, round(self.sw * s)), max(1, round(self.sh * s))), Image.LANCZOS)
        ox, oy = self.PAD + tx - self.m * s, self.TOP + ty - self.m * s
        over(im, sp, ox, oy, o)
        if caret:
            _, _, _, _, px, k = self.letters[n - 1]
            fs = self.line_fs[k]; lh = (1.1 if k == 0 else 1.2) * fs
            cx = self.PAD + tx + px * s; cy = self.TOP + ty + (self.line_top[k] + lh - fs * .86) * s
            ImageDraw.Draw(im).rectangle((cx, cy, cx + max(2, 1.35 * s) - 1, cy + fs * .72 * s), fill=self.color + (255,))

INOUT2 = bezier(.65, 0, .2, 1)

class HeaderWordmark:
    """The wordmark in the site header's look (her notes and screenshot, Dec 17): EB Garamond 400, letter-spacing
    -.01em, "Creative" upright in ink, "Conviction" italic in the site pink, on the site's paper. Stacked, "Creative"
    over "Conviction", each centred, at the size of the guest's name on the card (her note, Dec 17, 5:08 PM). It
    types in at the homepage's pace (first letter at .5 s, one every .1 s, caret after the last letter shown) while
    the hosts' welcome plays over it, stays put, then fades as the card comes in. No grow.
    `length`: seconds until the card (the welcome's "Each episode..."); else typed + `hold` + `fade`."""
    START, STEP = .5, .1
    def __init__(self, size, hold=1.0, fade=.6, stacked=True, length=None):
        f1, f2 = F.SERIF(size), F.ITAL(size); self.size = size
        ls = -.01 * size
        lines = [[(c, f1, F.INK) for c in "Creative"], [(c, f2, F.PINK) for c in "Conviction"]]
        if not stacked: lines = [lines[0] + [(" ", f1, F.INK)] + lines[1]]
        bb = f1.getbbox("C"); self.cap_top, self.base = bb[1], f1.getbbox("e")[3]
        lead = size * 1.0                                   # baseline to baseline
        block = (self.base - self.cap_top) + lead * (len(lines) - 1)
        y0 = (H - block) / 2 - self.cap_top
        self.chars = []
        for i, ln in enumerate(lines):
            x, pos = 0.0, []
            for c, f, col in ln: pos.append((c, f, col, x)); x += f.getlength(c) + ls
            x0 = (W - (x - ls)) / 2
            self.chars += [(c, f, col, x0 + px, y0 + i * lead) for c, f, col, px in pos]
        self.letters = [k for k, ch in enumerate(self.chars) if ch[0] != " "]
        self.typed = self.START + len(self.letters) * self.STEP + .15
        self.d_fade = fade
        self.t_fade = (length - fade) if length else self.typed + hold
        self.t_fade = max(self.t_fade, self.typed)
        self.length = self.t_fade + fade
    def draw(self, im, t):
        if t < self.START: return
        L = len(self.letters)
        n = min(L, int((t - self.START) / self.STEP) + 1)
        upto = self.letters[n - 1]
        o = 1 - EASE(clip((t - self.t_fade) / self.d_fade))
        if o <= 0: return
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
        for c, f, col, x, y in self.chars[:upto + 1]:
            d.text((x, y), c, font=f, fill=col + (255,))
        if t < self.START + L * self.STEP:
            c, f, col, x, y = self.chars[upto]
            cx = x + f.getlength(c) + max(4, self.size * .05)
            d.rectangle((cx, y + self.cap_top, cx + max(3, self.size * .03), y + self.base), fill=F.INK + (255,))
        over(im, layer, 0, 0, o)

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

class StripeFolder:
    """The binder pull with every print colour as a tab (her note, Dec 17): the site's eight colours stack down the
    right edge as tabs, in the About page's order but with the guest's colour swapped into yellow's place (second);
    the tabs slide in, the guest's tab pops out further, then every stripe runs across the screen, the guest's first,
    the rest close behind, until the eight bands cover the screen."""
    def __init__(self, color):
        cols = list(F.PRINT); color = tuple(color)
        gi = min(range(len(cols)), key=lambda i: sum((a - b) ** 2 for a, b in zip(cols[i], color)))
        cols[gi], cols[1] = cols[1], cols[gi]          # the guest's colour where yellow was, yellow where the guest's was
        cols[1] = color
        self.cols, self.gi = cols, 1
        self.tab, self.pop, self.r = 60, 130, 24
        self.t_peek, self.t_pop, self.t_run, self.d_run, self.stagger = .35, (.45, .75), .85, .9, .04
        self.length = self.t_run + self.d_run + self.stagger * (len(cols) - 1)
    def left(self, i, t):
        x = W - self.tab * OUT(clip(t / self.t_peek))
        if i == self.gi: x -= self.pop * OUT(clip((t - self.t_pop[0]) / (self.t_pop[1] - self.t_pop[0])))
        lag = abs(i - self.gi) * self.stagger
        u = INOUT(clip((t - self.t_run - lag) / self.d_run))
        return x + (-self.r - 40 - x) * u
    def draw(self, im, t):
        d = ImageDraw.Draw(im); n = len(self.cols)
        for i, c in enumerate(self.cols):
            x = self.left(i, t)
            if x >= W: continue
            d.rounded_rectangle((x, round(i * H / n), W + 60, round((i + 1) * H / n) - 1), self.r, fill=c + (255,))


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


class NewsCard:
    """The newspaper-style guest card (her pick, Dec 15: card5_1). No lines, no logo, EB Garamond regular only.
    End state: the article title in a full-width highlight band at the top, the text touching the band's top and
    bottom like the site's titles; the full name across the width; the square photo centred under it; the role
    (bottom left) and the recording date (bottom right), two lines each, their last baselines on the photo's bottom.
    Animation (her notes, Dec 15), `total` seconds (5 by default; all beats scale with it):
      the title band is wiped on left to right in one swoop, like a highlighter or brush, big: the band fills the
      top of the card down to the name's baseline; then it shrinks home; as it shrinks the photo fades in;
      the name is typed out with a caret; then the role and the date are typed out at the same time; a short hold."""
    M, GAP, BAND_H, SIDE = 96, 56, 84, 48
    HL = (242, 191, 177)
    def __init__(self, photo, guest, title, role, recorded, total=6.0, highlight=True, typed_title=False):
        self.guest, self.title = guest, title
        self.highlight = highlight      # False: the title alone, no colour block behind it (Thais, Dec 17)
        d = ImageDraw.Draw(Image.new("RGB", (8, 8))); self.d = d
        x0, x1 = self.M, W - self.M; self.x0, self.x1 = x0, x1
        self.band_y = self.M
        self.t_size = self._touch(self.BAND_H)          # title size whose ink fills the band
        s = 400
        while d.textlength(guest, font=F.SERIF(s)) > x1 - x0: s -= 1
        self.nf = F.SERIF(s); cap = lambda f: f.getbbox("H")[1]
        self.name_top = self.band_y + self.BAND_H + self.GAP                  # cap top of the name
        self.name_y = self.name_top - cap(self.nf)                            # where PIL draws it
        self.name_base = self.name_y + self.nf.getbbox("H")[3]
        y = self.name_base + self.GAP
        self.ps = H - self.M - y; self.px = int((W - self.ps) / 2); self.py = y
        p = Image.open(photo).convert("RGB"); s = min(p.size)
        self.photo = p.crop(((p.width - s) // 2, (p.height - s) // 2, (p.width + s) // 2, (p.height + s) // 2)).resize((self.ps, self.ps), Image.LANCZOS).convert("RGBA")
        # role and date, two lines each, last baseline on the photo's bottom; typed out
        f = F.SERIF(self.SIDE); self.sf = f; ch = f.getbbox("H")[3] - f.getbbox("H")[1]; step = int(self.SIDE * 1.18)
        side_w = self.px - self.GAP - x0
        role_lines = [role] if d.textlength(role, font=f) <= side_w else self._split(role)
        date_lines = [recorded] if d.textlength(recorded, font=f) <= side_w and len(role_lines) == 1 else self._split(recorded)
        self.sides = []
        for lines, anchor in ((role_lines, "l"), (date_lines, "r")):
            top = self.py + self.ps - ch - step * (len(lines) - 1)
            self.sides.append([(ln, x0 if anchor == "l" else x1 - d.textlength(ln, font=f), top + i * step - f.getbbox("H")[1], anchor)
                               for i, ln in enumerate(lines)])
        # beats, seconds from the card's start, for a 5 s card; scaled to `total`
        k = total / 5.0
        self.t_wipe, self.d_wipe = 0, .7 * k
        self.t_shrink, self.d_shrink = 1.0 * k, .7 * k
        self.t_photo, self.d_photo = 1.35 * k, .55 * k
        self.t_name, self.d_name = 1.75 * k, .95 * k
        self.t_side, self.d_side = 2.85 * k, 1.0 * k
        self.typed_title = typed_title
        if typed_title:   # her note, Dec 17: the title types in at its final size first, then the name, then the two side lines
            self.t_title, self.d_title = 0, .9 * k
            self.t_photo, self.d_photo = 1.0 * k, .55 * k
            self.t_name, self.d_name = 1.05 * k, .95 * k
            self.t_side, self.d_side = 2.15 * k, 1.0 * k
        self.length = total
        # the big start: the band runs from the top margin to the name's baseline; the title as big as fits
        self.big_h = self.name_base - self.band_y
        s = 400
        while d.textlength(title, font=F.SERIF(s)) > (x1 - x0) * .94 or self._ink_h(s) > self.big_h: s -= 1
        self.big_size = s
        rnd = np.random.default_rng(3)        # the brush's ragged leading edge, fixed per card
        self.rag = np.convolve(rnd.normal(0, 1, H + 40), np.ones(25) / 25, "same")[20:20 + H] * 26
    def _split(self, txt):
        w = txt.split(); best = None
        for k in range(1, len(w)):
            a, b = " ".join(w[:k]), " ".join(w[k:])
            m = max(self.d.textlength(a, font=F.SERIF(self.SIDE)), self.d.textlength(b, font=F.SERIF(self.SIDE)))
            if best is None or m < best[0]: best = (m, [a, b])
        return best[1]
    def _ink_h(self, s):
        bb = F.SERIF(s).getbbox(self.title); return bb[3] - bb[1]
    def _touch(self, h):
        s = 10
        while self._ink_h(s + 1) <= h - 4: s += 1
        return s
    def _band(self, im, y, h, size, wipe=1.0):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
        if self.highlight: d.rectangle((self.x0, y, self.x1, y + h), fill=self.HL + (255,))
        f = F.SERIF(int(round(size))); bb = f.getbbox(self.title); w = d.textlength(self.title, font=f)
        d.text(((W - w) / 2, y + (h - (bb[3] - bb[1])) / 2 - bb[1]), self.title, font=f, fill=F.INK + (255,))
        if wipe < 1:   # a highlighter swept left to right: a soft, slightly ragged leading edge
            feather = 70
            edge = self.x0 - feather + (self.x1 - self.x0 + 2 * feather) * wipe
            xs = np.arange(W)[None, :]; e = edge + self.rag[:, None]
            m = np.clip((e - xs) / feather + .5, 0, 1)
            a = np.asarray(layer.getchannel("A"), dtype=np.float32) * m
            layer.putalpha(Image.fromarray(a.astype(np.uint8)))
        im.alpha_composite(layer)
    def _type(self, d, x, y, txt, f, p, caret, t_rel):
        n = int(clip(p) * len(txt)); typed = txt[:n]; d.text((x, y), typed, font=f, fill=F.INK)
        if caret and (n < len(txt) or int(t_rel * 2.4) % 2 == 0):
            bb = f.getbbox("H"); cx = x + d.textlength(typed, font=f) + max(4, f.size * .05)
            d.rectangle((cx, y + bb[1], cx + max(3, f.size * .03), y + bb[3]), fill=F.INK)
    def draw(self, im, t):
        k = INOUT(clip((t - self.t_shrink) / self.d_shrink))
        h = self.big_h + (self.BAND_H - self.big_h) * k
        size = self.big_size + (self.t_size - self.big_size) * k
        a = EASE(clip((t - self.t_photo) / self.d_photo))
        if a > 0: over(im, self.photo, self.px, self.py, a)
        d = ImageDraw.Draw(im)
        if t >= self.t_name:
            self._type(d, self.x0, self.name_y, self.guest, self.nf, (t - self.t_name) / self.d_name,
                       t < self.t_side + .1, t - self.t_name)
        if t >= self.t_side:          # role and date at the same time; within each, line by line
            p = clip((t - self.t_side) / self.d_side)
            for lines in self.sides:
                tot = sum(len(ln) for ln, *_ in lines); done = 0
                for i, (ln, x, y, anchor) in enumerate(lines):
                    q = clip((p * tot - done) / len(ln)); done += len(ln)
                    if q <= 0: continue
                    last = i == len(lines) - 1
                    on = q < 1 or (last and t < self.t_side + self.d_side + .5)
                    self._type(d, x, y, ln, self.sf, q, on, t - self.t_side)
        if self.typed_title:
            f = F.SERIF(int(round(self.t_size))); bb = f.getbbox(self.title); w = d.textlength(self.title, font=f)
            y = self.band_y + (self.BAND_H - (bb[3] - bb[1])) / 2 - bb[1]
            self._type(d, (W - w) / 2, y, self.title, f, (t - self.t_title) / self.d_title, t < self.t_name, t - self.t_title)
            return
        self._band(im, self.band_y, h, size, OUT(clip((t - self.t_wipe) / self.d_wipe)))   # on top, so the big band covers the card as it shrinks


class NewsIntro(Intro):
    """Wordmark (sped up as before), then the newspaper guest card (card_seconds, 6 by default: her pick, Dec 15), then the folder."""
    def __init__(self, photo, guest, title, grain_png, blue, blue_edge, speed=1.0, role="", recorded="", card_seconds=6.0, highlight=True, wordmark="header", wm_seconds=None, folder="stripes"):
        super().__init__(photo, guest, title, grain_png, blue, blue_edge, speed)
        header = wordmark == "header"
        self.card = NewsCard(photo, guest, title, role, recorded, card_seconds, highlight, typed_title=header)
        self.typed_wm = wordmark in ("typed", "header")
        if header:          # the header logo, stacked, at the guest name's size, until the welcome's "Each episode" (Dec 17)
            self.wm = HeaderWordmark(self.card.nf.size, length=wm_seconds); self.t_card = self.wm.length
        elif self.typed_wm:   # the homepage's typed wordmark, at the site's own timing (her note, Dec 17)
            self.wm = TypedWordmark(); self.t_card = self.wm.length
        else:
            self.t_card = (self.t_wm_out + .95) / self.speed     # real seconds when the wordmark has gone
        self.length = self.t_card + self.card.length
        if folder == "stripes":   # every print colour as a tab, the guest's pops, all run across (her note, Dec 17)
            self.stripes = StripeFolder(blue)
            self.d_folder = self.stripes.length
            self.folder_length = self.d_folder + self.folder_hold + self.folder_fade
        else:
            self.stripes = None
    def folder_frame(self, t, base):
        if not self.stripes: return super().folder_frame(t, base)
        if t < self.d_folder + self.folder_hold:
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            self.stripes.draw(layer, t)
            paper = Image.new("RGBA", (W, H), F.PAPER + (255,)); paper.alpha_composite(layer)
            return Image.composite(F.finish(paper.convert("RGB"), self.G), base.convert("RGB"), layer.split()[3])
        k = EASE(clip((t - self.d_folder - self.folder_hold) / self.folder_fade))
        full = Image.new("RGBA", (W, H), F.PAPER + (255,)); self.stripes.draw(full, self.d_folder)
        out = Image.blend(full.convert("RGB"), Image.new("RGB", (W, H), F.PAPER), k)
        return F.finish(out, self.G)
    def frame(self, t):
        im = Image.new("RGBA", (W, H), F.PAPER + (255,))
        if t < self.t_card:
            if self.typed_wm: self.wm.draw(im, t)
            else: self.wm.draw(im, t * self.speed, fade=1 - EASE(clip((t * self.speed - self.t_wm_out) / .9)))
        else:
            self.card.draw(im, t - self.t_card)
        return F.finish(im.convert("RGB"), self.G)
